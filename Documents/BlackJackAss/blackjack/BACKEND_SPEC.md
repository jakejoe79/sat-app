# BlackJack Backend Specification

## Overview
Production-ready hand result tracking and analytics backend for blackjack strategy training. Uses a StatsRegistry pattern with streaming accumulators for numeric stats and frequency counters for categorical data. Single source of truth: backend stores authoritative session logs, frontend queries for snapshots.

---

## Recommended Backend Architecture

### Components

#### 1. BlackjackStatsAggregator
- Rolling stats that update in O(1) per event
- Maintains all accumulators (numeric, categorical, grouped, time-series)
- Generates snapshots on demand
- No persistence (memory-only)

#### 2. EventStore (Abstract Interface)
```python
class EventStore:
    """Abstract interface for event storage"""
    def append(self, event: dict) -> None:
        """Add an event"""
        pass
    
    def get_all(self) -> list:
        """Get all events"""
        pass
    
    def get_range(self, start_ts: int, end_ts: int) -> list:
        """Get events in time range"""
        pass
    
    def clear(self) -> None:
        """Clear all events"""
        pass
```

#### 3. MemoryEventStore (Rolling Buffer with Ring Buffer)
```python
class MemoryEventStore(EventStore):
    """In-memory rolling buffer for real-time sessions (bounded memory)"""
    def __init__(self, limit: int = 5000):
        self.limit = limit
        self.events = []
    
    async def append(self, event: dict) -> None:
        """Add event, maintaining ring buffer (FIFO when full)"""
        self.events.append(event)
        if len(self.events) > self.limit:
            self.events.pop(0)  # Remove oldest
    
    async def get_all(self) -> list:
        """Get all events (last N only)"""
        return self.events.copy()
    
    async def get_range(self, start_ts: int, end_ts: int) -> list:
        """Get events in time range"""
        return [e for e in self.events if start_ts <= e["ts"] <= end_ts]
    
    async def clear(self) -> None:
        """Clear all events"""
        self.events = []
```

#### 4. TempSqliteEventStore (Temp DB for Simulator)
```python
class TempSqliteEventStore(EventStore):
    """Temporary SQLite DB for simulator runs (survives process crash)"""
    def __init__(self, session_id: str, use_memory: bool = False):
        import sqlite3
        import tempfile
        import os
        
        if use_memory:
            db_path = ":memory:"
        else:
            db_path = os.path.join(tempfile.gettempdir(), f"blackjack_{session_id}.db")
        
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path)
        self.cursor = self.conn.cursor()
        self._init_schema()
    
    def _init_schema(self):
        """Create events table with indexed columns"""
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ts INTEGER NOT NULL,
                rules_id VARCHAR(50),
                source VARCHAR(50),
                casino_label VARCHAR(100),
                mode VARCHAR(20),
                data TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        # Create indexes for filtering
        self.cursor.execute("CREATE INDEX IF NOT EXISTS idx_ts ON events(ts)")
        self.cursor.execute("CREATE INDEX IF NOT EXISTS idx_rules_id ON events(rules_id)")
        self.cursor.execute("CREATE INDEX IF NOT EXISTS idx_source ON events(source)")
        self.cursor.execute("CREATE INDEX IF NOT EXISTS idx_casino ON events(casino_label)")
        self.cursor.execute("CREATE INDEX IF NOT EXISTS idx_mode ON events(mode)")
        self.conn.commit()
    
    async def append(self, event: dict) -> None:
        """Add event to DB"""
        import json
        self.cursor.execute(
            """INSERT INTO events (ts, rules_id, source, casino_label, mode, data)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (
                event.get("ts"),
                event.get("rulesId"),
                event.get("source"),
                event.get("casinoLabel"),
                event.get("mode"),
                json.dumps(event)
            )
        )
        self.conn.commit()
    
    async def get_all(self) -> list:
        """Get all events"""
        import json
        self.cursor.execute("SELECT data FROM events ORDER BY ts")
        return [json.loads(row[0]) for row in self.cursor.fetchall()]
    
    async def get_range(self, start_ts: int, end_ts: int) -> list:
        """Get events in time range"""
        import json
        self.cursor.execute(
            "SELECT data FROM events WHERE ts BETWEEN ? AND ? ORDER BY ts",
            (start_ts, end_ts)
        )
        return [json.loads(row[0]) for row in self.cursor.fetchall()]
    
    async def filter_by(self, **kwargs) -> list:
        """Filter events by column values (rulesId, source, casinoLabel, mode)"""
        import json
        
        where_clauses = []
        params = []
        
        if "rulesId" in kwargs:
            where_clauses.append("rules_id = ?")
            params.append(kwargs["rulesId"])
        if "source" in kwargs:
            where_clauses.append("source = ?")
            params.append(kwargs["source"])
        if "casinoLabel" in kwargs:
            where_clauses.append("casino_label = ?")
            params.append(kwargs["casinoLabel"])
        if "mode" in kwargs:
            where_clauses.append("mode = ?")
            params.append(kwargs["mode"])
        
        where_sql = " AND ".join(where_clauses) if where_clauses else "1=1"
        query = f"SELECT data FROM events WHERE {where_sql} ORDER BY ts"
        
        self.cursor.execute(query, params)
        return [json.loads(row[0]) for row in self.cursor.fetchall()]
    
    async def clear(self) -> None:
        """Clear all events"""
        self.cursor.execute("DELETE FROM events")
        self.conn.commit()
    
    async def close(self) -> None:
        """Close DB connection and cleanup temp file"""
        self.conn.close()
        if self.db_path != ":memory:":
            import os
            try:
                os.remove(self.db_path)
            except:
                pass
```

#### 5. StatsSession (One per Dashboard Context)
```python
class StatsSession:
    """Represents a single session with store + aggregator"""
    def __init__(self, session_id: str, store: EventStore, agg: BlackjackStatsAggregator, meta: dict = None):
        self.session_id = session_id
        self.store = store
        self.agg = agg
        self.meta = meta or {}
        self.created_at = time.time()
    
    async def ingest(self, event: dict) -> None:
        """Ingest a hand event"""
        await self.store.append(event)
        self.agg.ingest(event)
    
    def snapshot(self) -> dict:
        """Get instant stats snapshot"""
        return self.agg.snapshot()
    
    async def reset(self) -> None:
        """Reset session (clear store + aggregator)"""
        await self.store.clear()
        self.agg = BlackjackStatsAggregator()
    
    async def close(self) -> None:
        """Close session (cleanup resources)"""
        if hasattr(self.store, 'close'):
            await self.store.close()
```

#### 6. SessionManager (Manages All Sessions)
```python
class SessionManager:
    """Creates and manages sessions with appropriate event stores"""
    def __init__(self):
        self.sessions = {}  # session_id -> StatsSession
    
    async def create_session(self, session_id: str, session_type: str = "manual", storage: str = "memory", rolling_limit: int = 5000):
        """
        Create a new session.
        
        session_type: "manual" (real-time) or "sim" (simulator)
        storage: "memory" (rolling buffer) or "tempdb" (temp SQLite)
        rolling_limit: max events to keep in memory (for memory store)
        """
        if storage == "memory":
            event_store = MemoryEventStore(limit=rolling_limit)
        elif storage == "tempdb":
            event_store = TempSqliteEventStore(session_id=session_id, use_memory=False)
        else:
            raise ValueError(f"Unknown storage type: {storage}")
        
        session = StatsSession(
            session_id=session_id,
            store=event_store,
            agg=BlackjackStatsAggregator(),
            meta={
                "type": session_type,
                "storage": storage,
                "created_at": time.time()
            }
        )
        self.sessions[session_id] = session
        return session
    
    def get_session(self, session_id: str) -> StatsSession:
        """Get an existing session"""
        return self.sessions.get(session_id)
    
    async def ingest_hand(self, session_id: str, hand_event: dict) -> None:
        """Ingest a hand event into a session"""
        session = self.get_session(session_id)
        if not session:
            raise ValueError(f"Session not found: {session_id}")
        await session.ingest(hand_event)
    
    def get_snapshot(self, session_id: str) -> dict:
        """Get stats snapshot for a session"""
        session = self.get_session(session_id)
        if not session:
            raise ValueError(f"Session not found: {session_id}")
        return session.snapshot()
    
    async def reset_session(self, session_id: str) -> None:
        """Reset a session"""
        session = self.get_session(session_id)
        if not session:
            raise ValueError(f"Session not found: {session_id}")
        await session.reset()
    
    async def delete_session(self, session_id: str) -> None:
        """Delete a session and cleanup resources"""
        session = self.sessions.pop(session_id, None)
        if session:
            await session.close()
    
    def list_sessions(self) -> list:
        """List all active sessions"""
        return [
            {
                "session_id": sid,
                "type": s.meta.get("type"),
                "storage": s.meta.get("storage"),
                "created_at": s.created_at,
                "hands": s.agg.net.n
            }
            for sid, s in self.sessions.items()
        ]
```

---

## Architecture

### 1. Core Accumulators

#### A. StreamingAccumulator (Numeric Stats with Sum)
```python
class StreamingAccumulator:
    """Welford's algorithm for mean/variance/min/max + sum for totals"""
    def __init__(self):
        self.n = 0
        self.mean = 0.0
        self.M2 = 0.0
        self.min = float('inf')
        self.max = float('-inf')
        self.sum = 0.0
    
    def add(self, value: float):
        self.n += 1
        self.sum += value
        
        delta = value - self.mean
        self.mean += delta / self.n
        delta2 = value - self.mean
        self.M2 += delta * delta2
        
        self.min = min(self.min, value)
        self.max = max(self.max, value)
    
    def get_stats(self):
        variance = self.M2 / (self.n - 1) if self.n > 1 else 0
        std_dev = variance ** 0.5
        return {
            "count": self.n,
            "sum": round(self.sum, 4),
            "mean": round(self.mean, 4),
            "variance": round(variance, 4),
            "stdDev": round(std_dev, 4),
            "min": round(self.min, 4) if self.n > 0 else None,
            "max": round(self.max, 4) if self.n > 0 else None,
            "range": round(self.max - self.min, 4) if self.n > 0 else None,
        }
```

#### B. FrequencyCounter (Categorical Stats)
```python
class FrequencyCounter:
    """Tracks frequency of categorical values"""
    def __init__(self):
        self.n = 0
        self.map = {}  # key -> count
    
    def add(self, key: str):
        self.n += 1
        self.map[key] = self.map.get(key, 0) + 1
    
    def top_n(self, n: int = 10):
        """Return top N most frequent items"""
        sorted_items = sorted(self.map.items(), key=lambda x: x[1], reverse=True)
        return [
            {
                "key": key,
                "count": count,
                "probability": round(count / self.n, 4) if self.n > 0 else 0
            }
            for key, count in sorted_items[:n]
        ]
    
    def probability(self, key: str) -> float:
        """Get probability of a specific key"""
        count = self.map.get(key, 0)
        return count / self.n if self.n > 0 else 0
    
    def get_stats(self):
        """Get all frequencies as dict"""
        return {
            "total": self.n,
            "frequencies": self.top_n(len(self.map))
        }
```

#### C. Histogram (Bucketing for Floats)
```python
class Histogram:
    """Bucketing for continuous numeric values (e.g., netUnits: -0.5, +1.5)"""
    def __init__(self, bucket_size: float = 0.5):
        self.bucket_size = bucket_size
        self.buckets = {}  # bucket_key -> count
        self.n = 0
    
    def add(self, value: float):
        self.n += 1
        bucket_key = round(value / self.bucket_size) * self.bucket_size
        self.buckets[bucket_key] = self.buckets.get(bucket_key, 0) + 1
    
    def get_distribution(self):
        """Return sorted buckets with counts and probabilities"""
        sorted_buckets = sorted(self.buckets.items())
        return [
            {
                "bucket": round(bucket, 4),
                "count": count,
                "probability": round(count / self.n, 4) if self.n > 0 else 0
            }
            for bucket, count in sorted_buckets
        ]
```

#### D. GroupedStreamingStats (Grouped by Key)
```python
class GroupedStreamingStats:
    """Tracks streaming stats grouped by a key (e.g., by spot, by ruleset, by casino)"""
    def __init__(self):
        self.groups = {}  # key -> StreamingAccumulator
    
    def add(self, key: str, value: float):
        if key not in self.groups:
            self.groups[key] = StreamingAccumulator()
        self.groups[key].add(value)
    
    def top_by_mean(self, n: int = 10, direction: str = "asc"):
        """Return top N groups sorted by mean (asc=worst, desc=best)"""
        rows = [
            {
                "key": key,
                "count": acc.get_stats()["count"],
                "mean": acc.get_stats()["mean"],
                "sum": acc.get_stats()["sum"],
                "stdDev": acc.get_stats()["stdDev"],
            }
            for key, acc in self.groups.items()
            if acc.get_stats()["count"] > 0
        ]
        
        rows.sort(key=lambda x: x["mean"], reverse=(direction == "desc"))
        return rows[:n]
```

#### E. TimeSeries (Cumulative Bankroll, Drawdowns, Streaks)
```python
class TimeSeries:
    """Tracks time-series data: cumulative bankroll, streaks, drawdowns"""
    def __init__(self):
        self.points = []  # [{i, ts, cumulative_units, streak, drawdown}, ...]
        self.cumulative = 0
        self.streak = 0  # +N for wins, -N for losses
        self.max_drawdown = 0
        self.peak = 0
    
    def add(self, ts: int, net_units: float, outcome: str):
        self.cumulative += net_units
        
        # Track streak
        if outcome == "WIN":
            self.streak = max(1, self.streak + 1) if self.streak >= 0 else 1
        elif outcome == "LOSS":
            self.streak = min(-1, self.streak - 1) if self.streak <= 0 else -1
        else:  # PUSH
            self.streak = 0
        
        # Track drawdown
        if self.cumulative > self.peak:
            self.peak = self.cumulative
        drawdown = self.peak - self.cumulative
        if drawdown > self.max_drawdown:
            self.max_drawdown = drawdown
        
        self.points.append({
            "i": len(self.points),
            "ts": ts,
            "cumulative_units": round(self.cumulative, 4),
            "streak": self.streak,
            "drawdown": round(drawdown, 4)
        })
    
    def get_graph(self):
        """Return time-series for graphing"""
        return self.points
    
    def get_stats(self):
        """Return summary stats"""
        return {
            "final_cumulative": round(self.cumulative, 4),
            "max_drawdown": round(self.max_drawdown, 4),
            "current_streak": self.streak,
            "peak": round(self.peak, 4)
        }
```
```

---

### 2. BlackjackStatsAggregator (Main Aggregator)

```python
class BlackjackStatsAggregator:
    """Central aggregator for all streaming stats from resolved hands"""
    
    def __init__(self):
        # Numeric streaming stats
        self.net = StreamingAccumulator()      # profit/loss per hand
        self.bet = StreamingAccumulator()      # bet size per hand
        
        # Categorical frequencies
        self.outcomes = FrequencyCounter()     # WIN/LOSS/PUSH/BJ
        self.actions = FrequencyCounter()      # HIT/STAND/DOUBLE/SPLIT/SURRENDER
        self.spots = FrequencyCounter()        # "HARD_12_vs_6", "SOFT_18_vs_A", etc.
        self.mistakes = FrequencyCounter()     # "HARD_12_vs_6: HIT!=STAND"
        
        # Grouped streaming stats (for "worst spots", "by casino", "by rules")
        self.net_by_spot = GroupedStreamingStats()
        self.net_by_rules = GroupedStreamingStats()
        self.net_by_casino = GroupedStreamingStats()
        
        # Time-series tracking
        self.cum_net_series = TimeSeries()
        
        # Histogram for net units distribution
        self.net_histogram = Histogram(bucket_size=0.5)
    
    def ingest(self, ev: dict):
        """
        Ingest a resolved hand event.
        
        ev = {
            "ts": 1234567890,
            "rulesId": "6D_H17_DAS_LS_3to2",
            "playerKey": "HARD_12",
            "dealerUpcard": "6",
            "userAction": "HIT",
            "recommendedAction": "STAND",
            "outcome": "LOSS",
            "netUnits": -1,
            "betUnits": 1,
            "casinoLabel": "Bellagio",  # optional
            "source": "manual"  # optional
        }
        """
        # Numeric stats
        self.net.add(ev["netUnits"])
        self.bet.add(ev["betUnits"])
        
        # Histogram
        self.net_histogram.add(ev["netUnits"])
        
        # Categorical stats
        self.outcomes.add(ev["outcome"])
        self.actions.add(ev["userAction"])
        
        spot_key = f"{ev['playerKey']}_vs_{ev['dealerUpcard']}"
        self.spots.add(spot_key)
        
        # Mistakes
        if ev["userAction"] != ev["recommendedAction"]:
            mistake_key = f"{spot_key}: {ev['userAction']}!={ev['recommendedAction']}"
            self.mistakes.add(mistake_key)
        
        # Grouped stats
        self.net_by_spot.add(spot_key, ev["netUnits"])
        self.net_by_rules.add(ev["rulesId"], ev["netUnits"])
        if "casinoLabel" in ev:
            self.net_by_casino.add(ev["casinoLabel"], ev["netUnits"])
        
        # Time-series
        self.cum_net_series.add(ev["ts"], ev["netUnits"], ev["outcome"])
    
    def snapshot(self):
        """Get comprehensive stats snapshot"""
        net_stats = self.net.get_stats()
        bet_stats = self.bet.get_stats()
        
        return {
            "kpis": {
                "hands": net_stats["count"],
                "netUnitsTotal": net_stats["sum"],
                "netUnitsPerHand": net_stats["mean"],
                "stdDevPerHand": net_stats["stdDev"],
                "avgBet": bet_stats["mean"],
            },
            "distributions": {
                "outcomes": self.outcomes.top_n(10),
                "actions": self.actions.top_n(10),
                "netUnitsHistogram": self.net_histogram.get_distribution(),
            },
            "tables": {
                "topSpots": self.spots.top_n(10),
                "topMistakes": self.mistakes.top_n(10),
                "worstSpotsByMean": self.net_by_spot.top_by_mean(10, "asc"),
                "bestSpotsByMean": self.net_by_spot.top_by_mean(10, "desc"),
                "worstRulesetsByMean": self.net_by_rules.top_by_mean(10, "asc"),
                "bestRulesetsByMean": self.net_by_rules.top_by_mean(10, "desc"),
                "worstCasinosByMean": self.net_by_casino.top_by_mean(10, "asc"),
                "bestCasinosByMean": self.net_by_casino.top_by_mean(10, "desc"),
            },
            "series": {
                "cumulativeNet": self.cum_net_series.get_graph(),
                "seriesStats": self.cum_net_series.get_stats(),
            }
        }
```
    
    def ingest_hand(self, hand_result: dict):
        """
        Add a resolved hand to the registry.
        
        hand_result = {
            "ts": 1234567890,
            "rulesId": "6D_H17_DAS_LS_3to2",
            "mode": "coach",
            "userAction": "HIT",
            "recommendedAction": "STAND",
            "followedAdvice": False,
            "playerKey": "HARD_12",
            "dealerUpcard": "6",
            "betUnits": 1,
            "netUnits": -1,
            "outcome": "LOSS",
            "evDifference": -0.15,
            "playerTotal": 12,
            "dealerTotal": 20,
            "playerBusted": False,
            "dealerBusted": False
        }
        """
        # Numeric stats
        self.net_units.add(hand_result["netUnits"])
        self.bet_units.add(hand_result["betUnits"])
        self.ev_difference.add(hand_result.get("evDifference", 0))
        
        # Categorical stats
        self.outcomes.add(hand_result["outcome"])
        self.user_actions.add(hand_result["userAction"])
        self.recommended_actions.add(hand_result["recommendedAction"])
        self.modes.add(hand_result["mode"])
        
        # Spot (player key vs dealer upcard)
        spot_key = f"{hand_result['playerKey']}_vs_{hand_result['dealerUpcard']}"
        self.spots.add(spot_key)
        
        # Mistakes (user action != recommended action)
        if hand_result["userAction"] != hand_result["recommendedAction"]:
            mistake_key = f"{spot_key}: {hand_result['userAction']}!={hand_result['recommendedAction']}"
            self.mistakes.add(mistake_key)
        
        # Composite metrics
        self.total_hands += 1
        if hand_result.get("followedAdvice", False):
            self.followed_advice_count += 1
    
    def snapshot(self):
        """Get comprehensive stats snapshot"""
        strategy_adherence = (
            (self.followed_advice_count / self.total_hands * 100)
            if self.total_hands > 0
            else 0
        )
        
        return {
            "numeric": {
                "netUnits": self.net_units.get_stats(),
                "betUnits": self.bet_units.get_stats(),
                "evDifference": self.ev_difference.get_stats(),
            },
            "categorical": {
                "outcomes": self.outcomes.get_stats(),
                "userActions": self.user_actions.get_stats(),
                "recommendedActions": self.recommended_actions.get_stats(),
                "modes": self.modes.get_stats(),
            },
            "topItems": {
                "topSpots": self.spots.top_n(10),
                "topMistakes": self.mistakes.top_n(10),
            },
            "composite": {
                "totalHands": self.total_hands,
                "strategyAdherence": round(strategy_adherence, 2),
                "followedAdviceCount": self.followed_advice_count,
            }
        }
```

---

## 8. Data Flow

### A. Dealer/Table Sim Mode
1. Game engine resolves hand (cards dealt, actions taken, settlement)
2. Compute: `netUnits`, `betUnits`, `evDifference`
3. Build `handResultEvent` object
4. POST `/sessions/{sessionId}/hands` with event
5. Backend: `stats.ingest_hand(event)` → updates registry
6. Frontend: calls `GET /sessions/{sessionId}/stats` → gets snapshot

### B. Coach Mode
Same as Dealer/Table Sim, but also include:
- `recommendedAction` (from strategy engine)
- `followedAdvice` (boolean)

### C. Quiz Mode
May not have full settlement. Still log:
- `playerKey` (spot)
- `dealerUpcard`
- `userAction` (player's choice)
- `recommendedAction` (correct answer)
- `followedAdvice` (did they choose correctly?)

---

## 9. Database Schema

### hand_results table
```sql
CREATE TABLE hand_results (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL,
  session_id UUID NOT NULL,
  ts BIGINT NOT NULL,
  rules_id VARCHAR(50) NOT NULL,
  mode VARCHAR(20) NOT NULL,
  
  user_action VARCHAR(20) NOT NULL,
  recommended_action VARCHAR(20) NOT NULL,
  followed_advice BOOLEAN NOT NULL,
  
  player_key VARCHAR(20) NOT NULL,
  dealer_upcard VARCHAR(2) NOT NULL,
  
  bet_units FLOAT NOT NULL,
  net_units FLOAT NOT NULL,
  outcome VARCHAR(20) NOT NULL,
  ev_difference FLOAT,
  
  player_total INT,
  dealer_total INT,
  player_busted BOOLEAN,
  dealer_busted BOOLEAN,
  
  created_at TIMESTAMP DEFAULT NOW(),
  INDEX idx_user_session (user_id, session_id),
  INDEX idx_outcome (outcome),
  INDEX idx_followed_advice (followed_advice)
);
```

### sessions table
```sql
CREATE TABLE sessions (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL,
  mode VARCHAR(20) NOT NULL,
  rules_id VARCHAR(50) NOT NULL,
  started_at TIMESTAMP DEFAULT NOW(),
  ended_at TIMESTAMP,
  hand_count INT DEFAULT 0,
  net_units FLOAT DEFAULT 0,
  INDEX idx_user_id (user_id)
);
```

---

## 5. API Endpoints (Minimal but Complete)

### Sessions
```
POST   /api/sessions
       body: { type: "manual" | "sim", storage: "memory" | "tempdb", rollingLimit?: 5000 }
       returns: { sessionId, meta }

GET    /api/sessions
       returns: list of all active sessions

GET    /api/sessions/{sessionId}
       returns: session metadata + current snapshot

DELETE /api/sessions/{sessionId}
       cleanup + remove from manager
```

### Hand Events
```
POST   /api/sessions/{sessionId}/events
       body: canonical HandResolvedEvent
       action: session.ingest(event)
       returns: { success, snapshot }

GET    /api/sessions/{sessionId}/events
       returns: all events (last N for memory, all for tempdb)

GET    /api/sessions/{sessionId}/events?start={ts}&end={ts}
       returns: events in time range
```

### Stats & Snapshots
```
GET    /api/sessions/{sessionId}/snapshot
       returns: session.snapshot() (KPIs, top spots, mistakes, cumulative series)

GET    /api/sessions/{sessionId}/snapshot/by-ruleset/{rulesId}
       (tempdb only) filtered snapshot for specific ruleset

GET    /api/sessions/{sessionId}/snapshot/by-casino/{casinoLabel}
       (tempdb only) filtered snapshot for specific casino

GET    /api/sessions/{sessionId}/snapshot/by-source/{source}
       (tempdb only) filtered snapshot for specific source (manual/sim)
```

### Session Management
```
POST   /api/sessions/{sessionId}/reset
       clear events + reset aggregator

DELETE /api/sessions/{sessionId}
       cleanup temp DB file + remove from SessionManager
```

---

---

## 6. Filtering & Snapshot Strategy

### For Manual Real-Time Sessions (Memory Store)
- Keep it simple: rolling snapshot + last N events
- No filtering (memory store doesn't support it efficiently)
- Complete real-time KPIs from aggregator
- Memory bounded to ~5000 events

### For Simulator Sessions (TempDB Store)
- Temp DB enables any filter/drilldown
- Maintain indexed columns: ts, rulesId, source, casinoLabel, mode
- Compute filtered snapshot on demand by:
  1. Query events from DB with filters
  2. Create temporary aggregator
  3. Ingest filtered events
  4. Return snapshot

### Filtering Options
```python
# Example: Get stats for only "6D_H17_DAS_LS_3to2" ruleset
filtered_events = await session.store.filter_by(rulesId="6D_H17_DAS_LS_3to2")
temp_agg = BlackjackStatsAggregator()
for event in filtered_events:
    temp_agg.ingest(event)
filtered_snapshot = temp_agg.snapshot()
```

---

## 7. Response Format

### POST /sessions/{sessionId}/hands
**Request:**
```json
{
  "ts": 1234567890,
  "rulesId": "6D_H17_DAS_LS_3to2",
  "mode": "coach",
  "userAction": "HIT",
  "recommendedAction": "STAND",
  "followedAdvice": false,
  "playerKey": "HARD_12",
  "dealerUpcard": "6",
  "betUnits": 1,
  "netUnits": -1,
  "outcome": "LOSS",
  "evDifference": -0.15,
  "playerTotal": 12,
  "dealerTotal": 20,
  "playerBusted": false,
  "dealerBusted": false
}
```

**Response:**
```json
{
  "success": true,
  "handId": "uuid",
  "stats": {
    "numeric": {
      "netUnits": {
        "count": 42,
        "mean": -0.05,
        "variance": 0.95,
        "stdDev": 0.97,
        "min": -2,
        "max": 1.5
      },
      "betUnits": {
        "count": 42,
        "mean": 1.2,
        "variance": 0.1,
        "stdDev": 0.32,
        "min": 1,
        "max": 3
      },
      "evDifference": {
        "count": 42,
        "mean": -0.08,
        "variance": 0.02,
        "stdDev": 0.14,
        "min": -0.5,
        "max": 0.3
      }
    },
    "categorical": {
      "outcomes": {
        "total": 42,
        "frequencies": [
          {"key": "LOSS", "count": 18, "probability": 0.4286},
          {"key": "WIN", "count": 16, "probability": 0.3810},
          {"key": "PUSH", "count": 8, "probability": 0.1905}
        ]
      },
      "userActions": {
        "total": 42,
        "frequencies": [
          {"key": "HIT", "count": 20, "probability": 0.4762},
          {"key": "STAND", "count": 15, "probability": 0.3571},
          {"key": "DOUBLE", "count": 7, "probability": 0.1667}
        ]
      }
    },
    "topItems": {
      "topSpots": [
        {"key": "HARD_12_vs_6", "count": 5, "probability": 0.1190},
        {"key": "HARD_16_vs_10", "count": 4, "probability": 0.0952},
        {"key": "SOFT_18_vs_A", "count": 3, "probability": 0.0714}
      ],
      "topMistakes": [
        {"key": "HARD_12_vs_6: HIT!=STAND", "count": 2, "probability": 0.0476},
        {"key": "HARD_16_vs_10: STAND!=HIT", "count": 1, "probability": 0.0238}
      ]
    },
    "composite": {
      "totalHands": 42,
      "strategyAdherence": 85.71,
      "followedAdviceCount": 36
    }
  }
}
```

### GET /sessions/{sessionId}/stats
Same stats object as above (without the hand being added).

---

## 10. Frontend Architecture

### State Management
```typescript
// Keep frontend state for fast UI updates
const [session, setSession] = useState(null);
const [stats, setStats] = useState(null);
const [currentHand, setCurrentHand] = useState(null);

// After resolving a hand:
const handleResolveHand = async (handResult) => {
  const response = await fetch(`/api/sessions/${sessionId}/hands`, {
    method: 'POST',
    body: JSON.stringify(handResult)
  });
  const data = await response.json();
  setStats(data.stats);  // Update UI with fresh stats
};
```

### UI Components
1. **Rule Preset Selector** - dropdown for "6D H17 DAS LS 3:2", etc.
2. **Mode Selector** - coach / coplayer / dealerSim / quiz
3. **Bankroll Input** - starting bankroll + unit size
4. **Game Display** - dealer upcard, player hand, buttons (Hit/Stand/Double/Split/Surrender)
5. **Bet Selector** - 1-10 units or slider
6. **Stats Dashboard**:
   - Avg net units/hand ± std dev
   - Outcome distribution (pie chart)
   - Top spots encountered
   - Top mistakes
   - Strategy adherence %

---

## 11. Implementation Priority

### Phase 1: Core Backend (Week 1)
- [x] StreamingAccumulator class
- [x] FrequencyCounter class
- [x] BlackjackStats registry
- [ ] Database schema (hand_results, sessions)
- [ ] POST /sessions/{sessionId}/hands endpoint
- [ ] GET /sessions/{sessionId}/stats endpoint

### Phase 2: Session Management (Week 2)
- [ ] POST /sessions (create session)
- [ ] GET /sessions (list sessions)
- [ ] GET /sessions/{sessionId} (get session details)
- [ ] PUT /sessions/{sessionId} (end session)
- [ ] DELETE /sessions/{sessionId}

### Phase 3: Frontend Integration (Week 3)
- [ ] Rule preset selector
- [ ] Mode selector
- [ ] Game display (dealer upcard, player hand)
- [ ] Action buttons (Hit/Stand/Double/Split/Surrender)
- [ ] Bet selector
- [ ] Stats dashboard

### Phase 4: Game Engine (Week 4)
- [ ] Card dealing logic
- [ ] Hand evaluation (total, soft/hard, pairs)
- [ ] Strategy engine (recommend action)
- [ ] Settlement logic (compute netUnits, outcome)
- [ ] EV calculation

### Phase 5: Polish (Week 5)
- [ ] Error handling
- [ ] Input validation
- [ ] Caching
- [ ] Performance optimization
- [ ] Documentation

---

## 12. Key Design Decisions

1. **Single Source of Truth**: Backend stores authoritative session logs. Frontend queries for snapshots.
2. **Streaming Stats**: No need to recompute from scratch. Registry updates incrementally.
3. **No Duplicate Accumulators**: Frontend doesn't maintain its own stats. It queries the backend.
4. **Categorical Keys**: Use strings like "HARD_12_vs_6" instead of numeric frequency maps.
5. **Mistake Tracking**: Automatically computed when `userAction != recommendedAction`.

---

## 13. Testing Checklist

- [ ] Add single hand
- [ ] Add bulk hands
- [ ] Stats update correctly
- [ ] Numeric stats (mean/variance) accurate
- [ ] Categorical frequencies correct
- [ ] Spot tracking works
- [ ] Mistake detection works
- [ ] Strategy adherence % correct
- [ ] Session creation/update/delete
- [ ] Concurrent requests
- [ ] Large session (1000+ hands)
- [ ] Data persists after restart
