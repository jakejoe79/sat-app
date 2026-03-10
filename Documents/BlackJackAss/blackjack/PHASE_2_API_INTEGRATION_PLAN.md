# Phase 2 API Integration Plan

**Status**: Planning  
**Date**: March 9, 2026

---

## Overview

This document outlines the API integration strategy for Phase 2 (splits/doubles/surrenders). The goal is to wire the new `RoundSimulator` into the API layer while:

1. **Preserving Phase 1 compatibility**: Existing endpoints remain unchanged
2. **Respecting the "no snapshot on write" rule**: Simulation endpoints return minimal responses
3. **Following established patterns**: Reuse existing request/response models and error handling

---

## Design Decisions

### 1. API Surface (Minimal / Phase 2 Additive)

**New endpoints** (Phase 2 specific):

```
POST /api/phase2/sessions/{session_id}/simulate_round
  Simulate exactly one round, ingest events, return minimal response
  
POST /api/phase2/sessions/{session_id}/simulate
  Simulate N rounds, ingest in chunks, return minimal response
```

**Rationale**:
- Separate namespace (`/api/phase2/`) keeps Phase 1 and Phase 2 distinct
- Minimal responses (no snapshot) avoid expensive aggregation on write path
- Clients fetch snapshot separately via existing `/api/sessions/{id}/snapshot`
- Follows same pattern as existing `/api/phase1/sessions/{id}/simulate`

### 2. Input Models

**SimulateRoundRequest** (new):
```python
{
  "rulesId": str,           # Required: rule preset ID
  "betUnits": float = 1.0,  # Optional: bet amount
  "seed": Optional[int],    # Optional: for deterministic testing
  "casinoLabel": Optional[str]
}
```

**SimulateRequest** (reuse existing):
```python
{
  "rulesId": str,
  "num_hands": int = 100,
  "casino_label": Optional[str]
}
```

**Rationale**:
- `rulesId` is the only required input (strategy is derived from rules)
- `betUnits` defaults to 1.0 (matches Phase 1)
- `seed` is optional for deterministic testing/reproduction (not exposed in production UI)
- `casinoLabel` for tracking/analytics

### 3. Output Models

**SimulateRoundResponse** (new):
```python
{
  "success": bool,
  "roundId": str,           # UUID of the round
  "handsIngested": int,     # Number of hands (1 for non-split, N for split)
  "ts": int                 # Timestamp (milliseconds)
}
```

**SimulateResponse** (reuse existing):
```python
{
  "success": bool,
  "hands_simulated": int,
  "snapshot": Optional[Dict]  # Only if ?includeSnapshot=true
}
```

**Rationale**:
- Minimal responses (no snapshot by default)
- `roundId` allows client to track which round was simulated
- `handsIngested` shows if a split occurred (1 vs N)
- Timestamp for audit trail

### 4. Implementation Wiring

**For each simulated round**:

```python
# 1. Create simulator with rules
sim = RoundSimulator(rules)

# 2. Generate round (may produce N hands if split)
resolved_hands = sim.generate_round(ts)

# 3. Bulk ingest all hands in single transaction
await session.ingest_bulk(resolved_hands)

# 4. Return minimal response
return SimulateRoundResponse(
    success=True,
    roundId=resolved_hands[0].roundId,
    handsIngested=len(resolved_hands),
    ts=ts
)
```

**Critical invariants**:
- All events carry `roundId` (shared by all hands in a split)
- All events carry `handId` (unique per hand)
- `splitIndex` and `totalSplitHands` set correctly
- `originPlayerKey` and `originDecision="SPLIT"` only on `splitIndex==0` when split occurs
- Phase 1 sessions remain unaffected (no synthetic IDs backfilled)

### 5. Determinism for Testing

**Design choice**: Support optional `seed` parameter for reproducible testing

**Rationale**:
- Enables CI/CD to reproduce specific scenarios
- Allows debugging of edge cases
- Does NOT affect production (seed is optional, defaults to random)
- Matches common pattern in simulation frameworks

**Implementation**:
```python
if seed is not None:
    random.seed(seed)
    # Simulator will use seeded RNG for draw_card()
```

---

## API Endpoints

### 1. POST /api/phase2/sessions/{session_id}/simulate_round

**Purpose**: Simulate exactly one round and ingest

**Request**:
```json
{
  "rulesId": "6D_H17_DAS_LS_3to2",
  "betUnits": 1.0,
  "seed": null,
  "casinoLabel": null
}
```

**Response** (200 OK):
```json
{
  "success": true,
  "roundId": "550e8400-e29b-41d4-a716-446655440000",
  "handsIngested": 2,
  "ts": 1710000000000
}
```

**Errors**:
- 400: Invalid rulesId, betUnits <= 0
- 404: Session not found
- 500: Unexpected error

### 2. POST /api/phase2/sessions/{session_id}/simulate

**Purpose**: Simulate N rounds and ingest in chunks

**Request**:
```json
{
  "rulesId": "6D_H17_DAS_LS_3to2",
  "num_hands": 100,
  "casinoLabel": null
}
```

**Response** (200 OK):
```json
{
  "success": true,
  "hands_simulated": 100,
  "snapshot": null
}
```

**Query parameters**:
- `?includeSnapshot=true` - Include full snapshot in response (expensive)

**Errors**:
- 400: Invalid rulesId, num_hands <= 0
- 404: Session not found
- 500: Unexpected error

---

## Implementation Checklist

### Phase 2A: API Endpoints (This Task)

- [ ] Create `SimulateRoundRequest` and `SimulateRoundResponse` models
- [ ] Create Phase 2 API router (`phase2_api.py`)
- [ ] Implement `POST /api/phase2/sessions/{id}/simulate_round`
- [ ] Implement `POST /api/phase2/sessions/{id}/simulate`
- [ ] Add input validation (rulesId, betUnits, num_hands)
- [ ] Add error handling (404, 400, 500)
- [ ] Wire into main FastAPI app

### Phase 2B: Integration Tests

- [ ] Test 404 on missing session
- [ ] Test 400 on invalid rulesId
- [ ] Test 400 on invalid betUnits (<=0)
- [ ] Test happy path: simulate_round → verify response fields
- [ ] Test happy path: simulate → verify response fields
- [ ] Test split detection: verify handsIngested > 1 when split occurs
- [ ] Test snapshot fetch: verify kpis.rounds incremented correctly
- [ ] Test backward compatibility: Phase 1 endpoints still work

### Phase 2C: Performance Verification

- [ ] Single round ingestion: < 100ms
- [ ] Batch simulation (100 hands): < 1s
- [ ] Snapshot query (10k hands): < 500ms

---

## Backward Compatibility

**Phase 1 endpoints remain unchanged**:
- `GET /api/phase1/rules`
- `GET /api/phase1/rules/{rules_id}`
- `POST /api/phase1/sessions/{id}/advice`
- `POST /api/phase1/sessions/{id}/simulate`
- `POST /api/phase1/sessions/{id}/events/split_round`

**Phase 2 endpoints are additive**:
- New namespace (`/api/phase2/`) prevents conflicts
- Existing sessions work with both Phase 1 and Phase 2 endpoints
- Phase 1 events (no Phase 2 fields) coexist with Phase 2 events

---

## Known Limitations

1. **Strategy table bug**: Strategy table recommends SPLIT on non-pairs
   - Caught by engine validation
   - Should be fixed in strategy table implementation
   - Simulator handles gracefully (raises ValueError)

2. **Surrender rarity**: Strategy table rarely recommends surrender
   - Expected behavior (surrender is rare in basic strategy)
   - Not a blocker for Phase 2

---

## Next Steps

1. Create Phase 2 API models and router
2. Implement endpoints with full error handling
3. Add comprehensive integration tests
4. Verify backward compatibility
5. Performance testing

