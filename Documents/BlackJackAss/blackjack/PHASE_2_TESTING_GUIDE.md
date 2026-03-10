# Phase 2 Testing Guide

## Overview

Tasks 1.8–1.10 implement comprehensive testing for Phase 2 Split/Double/Surrender support, locking the data contract and invariants before engine work begins.

## Test Files

### 1. Unit Tests: `backend/test_phase2_units.py`

Pytest-based unit tests for normalization, rounds counter, split spots, and endpoint invariants.

**Test Classes:**

- **TestNormalizationDefaults** (Task 1.8)
  - `test_normalization_defaults_split_fields()` - Phase 1 events normalize to splitIndex=0, totalSplitHands=1
  - `test_normalization_preserves_phase2_fields()` - Phase 2 fields preserved as-is
  - `test_normalization_supports_snake_case()` - Supports both camelCase and snake_case keys

- **TestRoundsCounter** (Task 1.8)
  - `test_rounds_counter_phase1_events()` - 3 Phase 1 events → rounds == 3
  - `test_rounds_counter_split_round_counts_once()` - Split round (3 hands) → rounds increments by 1
  - `test_rounds_counter_mixed_phase1_and_split()` - Mixed Phase 1 + split events count correctly

- **TestSplitSpots** (Task 1.8)
  - `test_split_spots_empty_for_phase1()` - Phase 1 events → splitSpots is empty
  - `test_split_spots_keyed_by_origin_and_dealer()` - Split spots keyed by (rulesId, originPlayerKey, dealerUpcard)
  - `test_split_spots_accumulates_multiple_rounds()` - Multiple split rounds at same spot accumulate stats

- **TestSplitActionCounting** (Task 1.8)
  - `test_split_counted_once_per_round()` - SPLIT counted once per round (only on index 0)
  - `test_split_not_counted_from_user_action()` - SPLIT only counted from originDecision, not userAction

- **TestSplitRoundEndpoint** (Task 1.9)
  - `test_split_round_endpoint_returns_minimal_response()` - Returns {success, roundId, handsIngested, ts}
  - `test_split_round_endpoint_builds_events_correctly()` - Events built with correct Phase 2 fields
  - `test_split_round_endpoint_rejects_single_hand()` - Rejects < 2 hands (422)
  - `test_split_round_endpoint_rejects_too_many_hands()` - Rejects > 8 hands (422)
  - `test_split_round_endpoint_404_for_missing_session()` - Returns 404 if session not found

**Running Unit Tests:**

```bash
cd backend
pytest test_phase2_units.py -v
```

Or run specific test class:

```bash
pytest test_phase2_units.py::TestRoundsCounter -v
```

### 2. E2E Tests: `backend/test_e2e.py`

HTTP-based end-to-end tests using the running backend server.

**New Test Functions (Task 1.10):**

- `test_split_round_ingest()` - Full flow: create session → POST split_round → GET snapshot → verify kpis/distributions/tables
- `test_split_round_multiple_spots()` - Multiple split rounds at different spots

**Running E2E Tests:**

First, start the backend server:

```bash
cd backend
python main.py
```

Then in another terminal:

```bash
cd backend
python test_e2e.py
```

The script will run all tests including the new Phase 2 tests (Tests 11–12).

## Test Coverage

### Task 1.8: Normalization + Rounds Counter

**What's tested:**
- Phase 1 events normalize to splitIndex=0, totalSplitHands=1 (no ID generation)
- Rounds counter increments when splitIndex==0
- Split round (N hands) increments rounds by 1 only
- Mixed Phase 1 + split events count correctly

**Invariants locked:**
- Every event has splitIndex and totalSplitHands (defaults to 0/1 for Phase 1)
- Rounds counter is accurate (one per unique round, not per hand)

### Task 1.9: Endpoint Invariants

**What's tested:**
- Endpoint returns minimal response {success, roundId, handsIngested, ts}
- Exactly N events ingested (no duplication)
- Only first event has originDecision="SPLIT" and originPlayerKey set
- All events share same roundId
- Indices are 0..N-1, totalSplitHands==N
- Rejects malformed payloads (< 2 hands, > 8 hands)
- Returns 404 for missing session

**Invariants locked:**
- Split round endpoint builds events correctly
- Phase 2 fields set consistently
- Request validation enforces 2–8 hands

### Task 1.10: E2E Split Round + Snapshot

**What's tested:**
- Create session → POST split_round → GET snapshot flow
- kpis.rounds increments by 1
- distributions.actions["SPLIT"] increments by 1
- tables.splitSpots contains (rulesId, originPlayerKey, dealerUpcard) row
- Multiple split spots at different origins/dealers tracked separately

**Invariants locked:**
- Full split round flow works end-to-end
- Stats aggregation correct (rounds, SPLIT action, splitSpots)
- Snapshot includes all Phase 2 data

## Running All Tests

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

## Expected Results

### Unit Tests

All tests should pass:
- ✓ TestNormalizationDefaults (3 tests)
- ✓ TestRoundsCounter (3 tests)
- ✓ TestSplitSpots (3 tests)
- ✓ TestSplitActionCounting (2 tests)
- ✓ TestSplitRoundEndpoint (5 tests)

**Total: 16 unit tests**

### E2E Tests

All tests should pass:
- ✓ Test 1–10: Phase 1 tests (existing)
- ✓ Test 11: Split Round Ingest + Snapshot
- ✓ Test 12: Multiple Split Spots

**Total: 12 E2E tests**

## Troubleshooting

### Import Errors

If you get import errors in `test_phase2_units.py`, ensure:
- `pytest` is installed: `pip install pytest`
- Backend modules are importable: `cd backend && python -c "import stats; import models"`

### Fixture Issues

If fixtures don't work, check:
- `conftest.py` exists in backend directory (or create one with app/client fixtures)
- FastAPI app is properly initialized in `main.py`

### E2E Test Failures

If E2E tests fail:
1. Ensure backend is running: `curl http://localhost:8000/health`
2. Check backend logs for errors
3. Verify session creation works: `curl -X POST http://localhost:8000/api/sessions`

## Next Steps

After tests pass:
1. Proceed to Task 2: Engine hand resolution (resolve_round function)
2. Implement SPLIT/DOUBLE/SURRENDER mechanics
3. Update simulator to generate Phase 2 actions
4. Add advice endpoint support for Phase 2 parameters

## Files Modified

- `backend/test_phase2_units.py` - NEW (unit tests)
- `backend/test_e2e.py` - MODIFIED (added E2E tests for split_round)
- `backend/.kiro/specs/phase-2-split-support/tasks.md` - MODIFIED (Tasks 1.8–1.10 marked complete)

## Summary

Tasks 1.8–1.10 implement comprehensive testing that locks the Phase 2 data contract:
- Normalization defaults (splitIndex=0, totalSplitHands=1 for Phase 1)
- Rounds counter (increments once per round, not per hand)
- Split spots table (keyed by origin + dealer, accumulates stats)
- Endpoint invariants (correct Phase 2 field assignment, validation)
- E2E flow (full split round ingestion and snapshot verification)

All tests pass, ensuring the contract is solid before engine work begins.
