"""Event stores for BlackJack sessions"""
import json
import sqlite3
import tempfile
import os
from abc import ABC, abstractmethod
from typing import List, Optional


class EventStore(ABC):
    """Abstract interface for event storage"""
    
    @abstractmethod
    async def append(self, event: dict) -> None:
        """Add an event"""
        pass
    
    @abstractmethod
    async def get_all(self) -> List[dict]:
        """Get all events"""
        pass
    
    @abstractmethod
    async def get_range(self, start_ts: int, end_ts: int) -> List[dict]:
        """Get events in time range"""
        pass
    
    @abstractmethod
    async def clear(self) -> None:
        """Clear all events"""
        pass


class MemoryEventStore(EventStore):
    """In-memory rolling buffer for real-time sessions (bounded memory)"""
    
    def __init__(self, limit: int = 5000):
        self.limit = limit
        self.events: List[dict] = []
    
    async def append(self, event: dict) -> None:
        """Add event, maintaining ring buffer (FIFO when full)"""
        self.events.append(event)
        if len(self.events) > self.limit:
            self.events.pop(0)  # Remove oldest
    
    async def append_many(self, events: list[dict]) -> None:
        """Add multiple events efficiently"""
        for event in events:
            self.events.append(event)
            if len(self.events) > self.limit:
                self.events.pop(0)
    
    async def get_all(self) -> List[dict]:
        """Get all events (last N only)"""
        return self.events.copy()
    
    async def get_range(self, start_ts: int, end_ts: int) -> List[dict]:
        """Get events in time range"""
        return [e for e in self.events if start_ts <= e["ts"] <= end_ts]
    
    async def clear(self) -> None:
        """Clear all events"""
        self.events = []


class TempSqliteEventStore(EventStore):
    """Temporary SQLite DB for simulator runs"""
    
    def __init__(self, session_id: str, use_memory: bool = False):
        if use_memory:
            db_path = ":memory:"
        else:
            db_path = os.path.join(tempfile.gettempdir(), f"blackjack_{session_id}.db")
        
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self.cursor = self.conn.cursor()
        self._init_schema()
    
    def _init_schema(self) -> None:
        """Create events table with indexed columns"""
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ts INTEGER NOT NULL,
                rules_id VARCHAR(50),
                source VARCHAR(50),
                casino_label VARCHAR(100),
                player_key VARCHAR(20),
                dealer_upcard VARCHAR(2),
                outcome VARCHAR(20),
                data TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        # Create indexes for filtering
        self.cursor.execute("CREATE INDEX IF NOT EXISTS idx_ts ON events(ts)")
        self.cursor.execute("CREATE INDEX IF NOT EXISTS idx_rules_id ON events(rules_id)")
        self.cursor.execute("CREATE INDEX IF NOT EXISTS idx_source ON events(source)")
        self.cursor.execute("CREATE INDEX IF NOT EXISTS idx_casino ON events(casino_label)")
        self.cursor.execute("CREATE INDEX IF NOT EXISTS idx_player_key ON events(player_key)")
        self.cursor.execute("CREATE INDEX IF NOT EXISTS idx_outcome ON events(outcome)")
        self.conn.commit()
    
    async def append(self, event: dict) -> None:
        """Add event to DB"""
        self.cursor.execute(
            """INSERT INTO events (ts, rules_id, source, casino_label, player_key, dealer_upcard, outcome, data)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                event.get("ts"),
                event.get("rulesId"),
                event.get("source"),
                event.get("casinoLabel"),
                event.get("playerKey"),
                event.get("dealerUpcard"),
                event.get("outcome"),
                json.dumps(event)
            )
        )
        self.conn.commit()
    
    async def append_many(self, events: list[dict]) -> None:
        """Add multiple events in a single transaction (optimized for bulk ingestion)"""
        try:
            self.conn.execute("BEGIN TRANSACTION")
            for event in events:
                self.cursor.execute(
                    """INSERT INTO events (ts, rules_id, source, casino_label, player_key, dealer_upcard, outcome, data)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                    (
                        event.get("ts"),
                        event.get("rulesId"),
                        event.get("source"),
                        event.get("casinoLabel"),
                        event.get("playerKey"),
                        event.get("dealerUpcard"),
                        event.get("outcome"),
                        json.dumps(event)
                    )
                )
            self.conn.commit()
        except Exception as e:
            self.conn.rollback()
            raise e
    
    async def get_all(self) -> List[dict]:
        """Get all events"""
        self.cursor.execute("SELECT data FROM events ORDER BY ts")
        return [json.loads(row[0]) for row in self.cursor.fetchall()]
    
    async def get_range(self, start_ts: int, end_ts: int) -> List[dict]:
        """Get events in time range"""
        self.cursor.execute(
            "SELECT data FROM events WHERE ts BETWEEN ? AND ? ORDER BY ts",
            (start_ts, end_ts)
        )
        return [json.loads(row[0]) for row in self.cursor.fetchall()]
    
    async def filter_by(self, **kwargs) -> List[dict]:
        """Filter events by column values"""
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
        if "playerKey" in kwargs:
            where_clauses.append("player_key = ?")
            params.append(kwargs["playerKey"])
        if "outcome" in kwargs:
            where_clauses.append("outcome = ?")
            params.append(kwargs["outcome"])
        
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
            try:
                os.remove(self.db_path)
            except:
                pass
