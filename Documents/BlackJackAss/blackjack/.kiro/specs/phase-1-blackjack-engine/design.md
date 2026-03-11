# Phase 1: Blackjack Engine - Design

## Architecture Overview

The Phase 1 engine is built as a modular, stateless system with clear separation of concerns:

```
┌─────────────────────────────────────────────────────────────┐
│                      FastAPI Layer                           │
├─────────────────────────────────────────────────────────────┤
│  main.py (Phase 0 endpoints)                                │
│  phase1_api.py (Phase 1 endpoints)                          │
│  app_state.py (SessionManager singleton)                    │
└─────────────────────────────────────────────────────────────┘
                           ↓
┌─────────────────────────────────────────────────────────────┐
│                   Session Management                         │
├─────────────────────────────────────────────────────────────┤
│  SessionManager (creates/manages sessions)                  │
│  StatsSession (per-session state)                           │
│  EventStore (memory or SQLite)                              │
│  BlackjackStatsAggregator (stats computation)               │
└─────────────────────────────────────────────────────────────┘
                           ↓
┌─────────────────────────────────────────────────────────────┐
│                   Phase 1 Engine                             │
├─────────────────────────────────────────────────────────────┤
│  rules.py (RulesPreset, immutable config)                   │
│  strategy.py (basic strategy tables)                        │
│  advice.py (EVCalculator with caching)                      │
│  simulator.py (HandSimulator, hand generation)              │
│  engine.py (hand resolution logic)                          │
│  models.py (Pydantic request/response models)               │
└─────────────────────────────────────────────────────────────┘
```

---

## Core Components

### 1. RulesPreset (rules.py)

**Purpose:** Immutable configuration for a casino rule set.

**Design Decisions:**
- Frozen dataclass with slots for memory efficiency and hashability
- Enums for shoe model (INFINITE, FINITE) and surrender type (NONE, LATE, EARLY)
- Future-proofing fields for Phase 2+ (double_any_two, max_split_hands, resplit_aces, etc.)
- `to_dict()` method for FastAPI serialization

**Key Methods:**
- `surrender_allowed()` - Check if surrender is legal
- `to_dict()` - Convert to dict for API responses

**Immutability Guarantees:**
- `@dataclass(frozen=True, slots=True)` prevents mutation
- Hashable (can be used as dict key or in sets)
- Stable identity for caching

### 2. Hand Resolution Engine (engine.py)

**Purpose:** Resolve a single blackjack hand from initial deal through settlement.

**Design Decisions:**
- Pure functions (no state mutation)
- Enums for card values and hand outcomes
- Tuple-based hand representation (immutable)

**Key Functions:**
- `card_value(card: str) -> int` - Get numeric value of a card
- `hand_value(cards: List[str]) -> Tuple[int, bool]` - Get best hand value and soft flag
- `player_key(cards: List[str]) -> str` - Generate player key for strategy lookup (e.g., "HARD_12", "SOFT_18", "PAIR_AA")

**Hand Value Logic:**
- Aces count as 11 if possible without busting, else 1
- Returns (value, is_soft) tuple
- Soft hands have an ace counted as 11

### 3. Basic Strategy Tables (strategy.py)

**Purpose:** Provide O(1) lookup of recommended action for any player hand vs dealer upcard.

**Design Decisions:**
- Separate tables for each rule preset (H17 vs S17, DAS vs noDAS, etc.)
- Tables indexed by (player_key, dealer_upcard)
- Data-driven (tables are dicts, not hardcoded logic)
- Respects rule constraints (no DOUBLE if DAS=False, no SURRENDER if not allowed)

**Key Functions:**
- `get_strategy_table(rules_id: str) -> dict` - Get strategy table for a preset
- `get_recommended_action(rules_id: str, player_key: str, dealer_upcard: str) -> str` - O(1) lookup

**Strategy Coverage:**
- Hard totals: 5–20
- Soft totals: A2–A9
- Pairs: AA–99
- Respects rule constraints per preset

### 4. EV Calculator (advice.py)

**Purpose:** Compute expected value for each legal action using Monte Carlo simulation.

**Design Decisions:**
- Stateless (no session required)
- Monte Carlo with configurable trials (default 10k, max 200k)
- Infinite-deck model (probabilities don't change)
- Cache by (rules_id, player_cards, dealer_upcard, action)
- Cache key normalization: face cards → 10, sort 2-card hands

**Key Methods:**
- `simulate_action(player_cards, dealer_upcard, action) -> float` - Compute EV for one action
- `_cache_key(...)` - Generate normalized cache key
- `_draw_card()` - Draw random card from infinite deck

**Cache Optimization:**
- Normalize face cards (J/Q/K → 10)
- Sort 2-card hands for consistency
- Use rules_id string (stable) instead of object hash
- Expected hit rate: 80-90%

**EV Computation:**
- For each trial:
  - Deal player cards (given)
  - Deal dealer upcard (given)
  - Execute player action (HIT/STAND/DOUBLE/SURRENDER)
  - Dealer plays automatically (H17 or S17)
  - Compute outcome (WIN/LOSS/PUSH/BLACKJACK)
  - Accumulate net units
- Return average net units across trials

### 5. Hand Simulator (simulator.py)

**Purpose:** Bulk-generate hands using basic strategy for fast simulation.

**Design Decisions:**
- Deterministic (same seed = same sequence)
- Uses basic strategy (no EV computation per hand)
- Streaming generation (yields HandResolvedEvent objects)
- Integrates with session ingestion

**Key Methods:**
- `generate_hand(ts, casino_label) -> HandResolvedEvent` - Generate one hand
- `generate_hands(num_hands, casino_label) -> Generator` - Generate multiple hands
- `simulate_hands(...)` - Async generator for streaming ingestion

**Hand Generation:**
1. Deal player 2 cards
2. Deal dealer upcard
3. Look up recommended action via basic strategy
4. Execute action (HIT/STAND/DOUBLE/SURRENDER)
5. Dealer plays automatically
6. Compute outcome and net units
7. Yield HandResolvedEvent

### 6. Session Management (sessions.py)

**Purpose:** Manage per-session state (events + aggregated stats).

**Design Decisions:**
- StatsSession wraps EventStore + BlackjackStatsAggregator
- Event normalization at boundary (handles Pydantic + dicts)
- Streaming ingestion (no buffering)
- Snapshot generation on demand

**Key Methods:**
- `ingest(event)` - Normalize and ingest event
- `snapshot()` - Return current aggregated stats
- `reset()` - Clear all events and stats

**Event Normalization:**
- Handles Pydantic HandResolvedEvent models
- Handles camelCase dicts (from Phase 0 API)
- Handles snake_case dicts (internal)
- Safe handling of optional fields

### 7. Stats Aggregation (stats.py)

**Purpose:** Compute comprehensive statistics from ingested events.

**Design Decisions:**
- Streaming aggregation (no buffering)
- Frequency counters for distributions
- Histogram bucketing with floor() for predictability
- Source tracking (manual vs sim)
- Mistake detection (user_action != recommended_action)

**Key Metrics:**
- KPIs: hands, netUnitsTotal, netUnitsPerHand, stdDevPerHand, avgBet
- Distributions: outcomes, actions, sources, netUnitsHistogram
- Tables: topSpots, topMistakes, worstSpotsByMean, bestSpotsByMean, etc.
- Series: cumulativeNet (with streak/drawdown), seriesStats

### 8. API Layer (phase1_api.py)

**Purpose:** Expose Phase 1 functionality via REST endpoints.

**Design Decisions:**
- Reuse Phase 0 SessionManager (single source of truth)
- Pydantic models for request/response validation
- Proper error handling (400, 404, 500)
- Async/await for concurrency

**Endpoints:**
- `GET /api/phase1/rules` - List all rule presets
- `GET /api/phase1/rules/{rules_id}` - Get rule details
- `POST /api/phase1/sessions/{id}/advice` - Get strategy advice + EV
- `POST /api/phase1/sessions/{id}/simulate` - Simulate hands

**Request/Response Models:**
- AdviceRequest: rules_id, player_cards, dealer_upcard
- AdviceResponse: player_key, recommended_action, recommended_ev, evs (optional)
- SimulateRequest: rules_id, num_hands, casino_label (optional)
- SimulateResponse: success, hands_simulated, snapshot

---

## Data Flow

### Advice Flow
```
POST /api/phase1/sessions/{id}/advice
  ↓
Validate session exists
  ↓
Validate rules_id
  ↓
EVCalculator.simulate_action() for each legal action
  ↓
Return AdviceResponse with recommended_action + recommended_ev
```

### Simulation Flow
```
POST /api/phase1/sessions/{id}/simulate
  ↓
Validate session exists
  ↓
Validate rules_id
  ↓
HandSimulator.generate_hands() yields HandResolvedEvent objects
  ↓
For each hand:
  session.ingest(hand)  # Normalize + store + aggregate
  ↓
Return SimulateResponse with updated snapshot
```

### Manual Ingestion Flow
```
POST /api/sessions/{id}/events (Phase 0)
  ↓
Normalize event (camelCase → snake_case)
  ↓
session.ingest(normalized_event)
  ↓
Store event + aggregate stats
  ↓
Return 200 OK
```

---

## Caching Strategy

### EV Cache
- **Key:** (rules_id, normalized_player_cards, dealer_upcard, action)
- **Normalization:**
  - Face cards: J/Q/K → 10
  - Sort 2-card hands: [5, 10] and [10, 5] → same key
- **Hit Rate:** 80-90% (most hands repeat)
- **Invalidation:** Per-session (no cross-session cache)

### Strategy Cache
- **Key:** (rules_id, player_key, dealer_upcard)
- **Hit Rate:** 100% (deterministic lookup)
- **Invalidation:** Never (immutable tables)

---

## Error Handling

### Validation Errors (400)
- Invalid rules_id
- Invalid player_cards (wrong format, invalid rank, wrong count)
- Invalid dealer_upcard
- Impossible spots (player already busted)

### Not Found Errors (404)
- Session not found
- Rules preset not found

### Server Errors (500)
- Unexpected exceptions during simulation
- Database errors

---

## Performance Characteristics

### Strategy Lookup
- Time: <1ms (O(1) dict lookup)
- Memory: ~10KB per preset

### EV Computation (Cached)
- Time: <10ms
- Memory: ~1KB per cached result

### EV Computation (Uncached, 20k trials)
- Time: 50-100ms
- Memory: Temporary (freed after computation)

### Simulator
- Speed: >1000 hands/sec
- Memory: Constant (streaming)

### Session Ingestion
- Memory store: ~0.1ms per hand
- SQLite store: ~1-2ms per hand

---

## Extensibility Points

### Phase 2: Splits
- Add SPLIT action to strategy tables
- Update hand resolution to handle split hands
- Update EV calculator to handle split scenarios

### Phase 2: Finite Shoe
- Replace infinite-deck model with finite-shoe tracking
- Update card draw logic to respect shoe composition
- Adjust EV computation for composition-dependent probabilities

### Phase 2: Exact EV
- Replace Monte Carlo with recursive EV computation
- Memoize recursive calls for performance
- Validate against Monte Carlo results

### Phase 3: Card Counting
- Add count state to session
- Update strategy lookup to use count-dependent tables
- Update EV computation to use count-adjusted probabilities

---

## Testing Strategy

### Unit Tests
- Hand value computation (hard, soft, pairs)
- Player key generation
- Strategy lookup (all presets, all spots)
- EV computation (cached vs uncached)
- Event normalization

### Integration Tests
- Session creation → ingest → snapshot
- Advice endpoint (all presets, all spots)
- Simulation endpoint (deterministic, correct stats)
- Error handling (400, 404, 500)

### Performance Tests
- Strategy lookup <1ms
- EV computation <500ms (uncached)
- Simulator >1000 hands/sec
- Session ingestion <2ms per hand

---

## Deployment Considerations

### Dependencies
- FastAPI (async web framework)
- Pydantic (request/response validation)
- Python 3.9+ (type hints, dataclasses)

### Configuration
- EV cache size (configurable)
- EV trials (configurable, default 10k)
- Session storage (memory or SQLite)

### Monitoring
- EV cache hit rate
- Simulation speed (hands/sec)
- Error rates by endpoint
- Session count and memory usage

---

## Summary

Phase 1 is a modular, stateless engine with clear separation of concerns:
- **Rules:** Immutable, versioned, extensible
- **Strategy:** Data-driven, O(1) lookup, rule-aware
- **EV:** Monte Carlo with intelligent caching
- **Simulation:** Deterministic, streaming, fast
- **Session Management:** Reuses Phase 0 infrastructure
- **API:** Clean, validated, error-aware

Ready for production deployment and Phase 2 extensions.
