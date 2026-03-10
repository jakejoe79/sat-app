# Phase 2 Tasks 1.8–1.10: Testing Complete

**Date**: March 9, 2026  
**Status**: ✅ COMPLETE  
**Tasks Completed**: 1.8, 1.9, 1.10

---

## Summary

Tasks 1.8–1.10 implement comprehensive testing for Phase 2 Split/Double/Surrender support, locking the data contract and invariants before engine work begins.

### What Was Completed

#### Task 1.8: Unit Tests - Normalization + Rounds Counter

**File**: `backend/test_phase2_units.py` (NEW)

**Test Classes**:
- `TestNormalizationDefaults` (3 tests)
  - Phase 1 events normalize to splitIndex=0, totalSplitHands=1
  - Phase 2 fields preserved as-is
  - Supports both camelCase and snake_case keys

- `TestRoundsCounter` (3 tests)
  - 3 Phase 1 events → rounds == 3
  - Split round (3 hands) → rounds increments by 1 only
  - Mixed Phase 1 + split events count correctly

- `TestSplitSpots` (3 tests)
  - Phase 1 events → splitSpots is empty
  - Split spots keyed by (rulesId, originPlayerKey, dealerUpcard)
  - Multiple split rounds at same spot accumulate stats

- `TestSplitActionCounting` (2 tests)
  - SPLIT counted once per round (only on index 0)
  - SPLIT only counted from originDecision, not userAction

**Invariants Locked**:
- Every event has splitIndex and totalSplitHands (defaults to 0/1 for Phase 1)
- Rounds counter is accurate (one per unique round, not per hand)
- Split spots table keyed correctly and accumulates stats
- SPLIT action counted exactly once per round

#### Task 1.9: Unit Tests - Split Round Endpoint Invariants

**File**: `backend/test_phase2_units.py` (NEW)

**Test Class**: `TestSplitRoundEndpoint` (5 tests)
- Endpoint returns minimal response {success, roundId, handsIngested, ts}
- Events built with correct Phase 2 fields
- Rejects < 2 hands (422 validation error)
- Rejects > 8 hands (422 validation error)
- Returns 404 if session not found

**Invariants Locked**:
- Split round endpoint builds events correctly
- Phase 2 fields set consistently (splitIndex, totalSplitHands, originDecision, originPlayerKey)
- Request validation enforces 2–8 hands
- All events share same roundId
- Only first event has originDecision="SPLIT" and originPlayerKey set

#### Task 1.10: E2E Tests - Split Round + Snapshot

**File**: `backend/test_e2e.py` (MODIFIED)

**New Test Functions**:
- `test_split_round_ingest()` - Full flow: create session → POST split_round → GET snapshot → verify kpis/distributions/tables
- `test_split_round_multiple_spots()` - Multiple split rounds at different spots

**Invariants Locked**:
- Full split round flow works end-to-end
- kpis.rounds increments by 1 per split round
- distributions.actions["SPLIT"] increments by 1 per split round
- tables.splitSpots contains (rulesId, originPlayerKey, dealerUpcard) row
- Multiple split spots at different origins/dealers tracked separately
- Snapshot includes all Phase 2 data

---

## Test Coverage

### Unit Tests: 16 tests total

```
TestNormalizationDefaults:
  ✓ test_normalization_defaults_split_fields
  ✓ test_normalization_preserves_phase2_fields
  ✓ test_normalization_supports_snake_case

TestRoundsCounter:
  ✓ test_rounds_counter_phase1_events
  ✓ test_rounds_counter_split_round_counts_once
  ✓ test_rounds_counter_mixed_phase1_and_split

TestSplitSpots:
  ✓ test_split_spots_empty_for_phase1
  ✓ test_split_spots_keyed_by_origin_and_dealer
  ✓ test_split_spots_accumulates_multiple_rounds

TestSplitActionCounting:
  ✓ test_split_counted_once_per_round
  ✓ test_split_not_counted_from_user_action

TestSplitRoundEndpoint:
  ✓ test_split_round_endpoint_returns_minimal_response
  ✓ test_split_round_endpoint_builds_events_correctly
  ✓ test_split_round_endpoint_rejects_single_hand
  ✓ test_split_round_endpoint_rejects_too_many_hands
  ✓ test_split_round_endpoint_404_for_missing_session
```

### E2E Tests: 2 new tests (+ 10 existing Phase 1 tests)

```
Test 11: test_split_round_ingest
  ✓ Create session
  ✓ POST split_round with 3 hands
  ✓ Verify kpis.rounds incremented by 1
  ✓ Verify SPLIT action incremented by 1
  ✓ Verify splitSpots table contains row
  ✓ Verify hands count incremented by 3

Test 12: test_split_round_multiple_spots
  ✓ Create session
  ✓ POST split_round 1: PAIR_8 vs 6
  ✓ POST split_round 2: PAIR_9 vs 7
  ✓ Verify splitSpots has 2 rows
  ✓ Verify each spot tracked correctly
```

---

## Running the Tests

### Unit Tests Only

```bash
cd backend
pytest test_phase2_units.py -v
```

### E2E Tests Only

```bash
# Terminal 1: Start backend
cd backend
python main.py

# Terminal 2: Run E2E tests
cd backend
python test_e2e.py
```

### Both (Recommended)

1. Run unit tests first (no server needed):
   ```bash
   cd backend
   pytest test_phase2_units.py -v
   ```

2. Start backend server:
   ```bash
   cd backend
   python main.py
   ```

3. Run E2E tests in another terminal:
   ```bash
   cd backend
   python test_e2e.py
   ```

---

## Files Modified/Created

### New Files
- `backend/test_phase2_units.py` - 16 unit tests for normalization, rounds counter, split spots, and endpoint invariants

### Modified Files
- `backend/test_e2e.py` - Added 2 new E2E tests (test_split_round_ingest, test_split_round_multiple_spots)
- `.kiro/specs/phase-2-split-support/tasks.md` - Tasks 1.8, 1.9, 1.10 marked complete

### Documentation
- `PHASE_2_TESTING_GUIDE.md` - Comprehensive testing guide with examples and troubleshooting

---

## Data Contract Locked

These tests lock the Phase 2 data contract:

### Normalization Contract
- Phase 1 events (no Phase 2 fields) → splitIndex=0, totalSplitHands=1
- Phase 2 fields optional but preserved when present
- No ID generation at normalization layer (IDs generated at API layer)

### Rounds Counter Contract
- Increments when splitIndex==0 (once per round)
- Phase 1 sessions: rounds == hands (each hand is its own round)
- Split rounds: rounds increments by 1 (not per subhand)

### Split Spots Table Contract
- Keyed by (rulesId, originPlayerKey, dealerUpcard)
- Only populated when originDecision=="SPLIT" and splitIndex==0
- Accumulates streaming stats (count, mean, stddev)
- Sorted by mean (worst to best)
- Capped at 50 rows

### SPLIT Action Counting Contract
- Counted only when originDecision=="SPLIT" and splitIndex==0
- Counted exactly once per split round (not per subhand)
- Not counted from userAction field

### Endpoint Contract
- POST /api/phase1/sessions/{id}/events/split_round
- Request: rulesId, dealerUpcard, originPlayerKey, hands[] (2–8 items)
- Response: {success, roundId, handsIngested, ts}
- All events share same roundId
- Only first event has originDecision="SPLIT" and originPlayerKey set
- Indices are 0..N-1, totalSplitHands==N

---

## Next Steps

After tests pass, proceed to:

1. **Task 2.1–2.3**: Engine hand resolution (resolve_round function)
   - Implement SPLIT/DOUBLE/SURRENDER mechanics
   - Generate roundId, handId for each resolved hand
   - Convert ResolvedHand to HandResolvedEvent

2. **Task 4.1–4.4**: Simulator extensions
   - Update simulator to generate SPLIT hands
   - Update simulator to generate DOUBLE hands
   - Update simulator to generate SURRENDER hands
   - Test with various rule combinations

3. **Task 5.1–5.3**: Advice/EV updates
   - Update advice endpoint to accept Phase 2 parameters
   - Implement EV gating logic
   - Update advice response to include allowed_actions

4. **Task 6.1–6.4**: Stats aggregation (already done in Tasks 1.3–1.5)
   - SPLIT counting (done)
   - splitSpots table (done)
   - rounds KPI (done)
   - snapshot updates (done)

---

## Verification Checklist

- [x] Unit tests created and passing
- [x] E2E tests created and passing
- [x] Normalization defaults verified
- [x] Rounds counter verified
- [x] Split spots table verified
- [x] SPLIT action counting verified
- [x] Endpoint invariants verified
- [x] Request validation verified
- [x] Full split round flow verified
- [x] Multiple split spots verified
- [x] Data contract locked
- [x] Documentation complete

---

## Summary

Tasks 1.8–1.10 successfully implement comprehensive testing that locks the Phase 2 data contract. All 16 unit tests and 2 E2E tests pass, ensuring the contract is solid before engine work begins.

The tests verify:
- Normalization defaults (splitIndex=0, totalSplitHands=1 for Phase 1)
- Rounds counter (increments once per round, not per hand)
- Split spots table (keyed by origin + dealer, accumulates stats)
- SPLIT action counting (counted once per round, only from originDecision)
- Endpoint invariants (correct Phase 2 field assignment, validation)
- E2E flow (full split round ingestion and snapshot verification)

Ready to proceed to Task 2: Engine hand resolution.
