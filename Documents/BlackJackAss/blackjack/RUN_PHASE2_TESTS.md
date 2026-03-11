# Quick Start: Running Phase 2 Tests (Tasks 1.8–1.10)

## Prerequisites

```bash
# Install pytest if not already installed
pip install pytest
```

## Option 1: Unit Tests Only (No Server Needed)

```bash
cd backend
pytest test_phase2_units.py -v
```

**Expected Output**:
```
test_phase2_units.py::TestNormalizationDefaults::test_normalization_defaults_split_fields PASSED
test_phase2_units.py::TestNormalizationDefaults::test_normalization_preserves_phase2_fields PASSED
test_phase2_units.py::TestNormalizationDefaults::test_normalization_supports_snake_case PASSED
test_phase2_units.py::TestRoundsCounter::test_rounds_counter_phase1_events PASSED
test_phase2_units.py::TestRoundsCounter::test_rounds_counter_split_round_counts_once PASSED
test_phase2_units.py::TestRoundsCounter::test_rounds_counter_mixed_phase1_and_split PASSED
test_phase2_units.py::TestSplitSpots::test_split_spots_empty_for_phase1 PASSED
test_phase2_units.py::TestSplitSpots::test_split_spots_keyed_by_origin_and_dealer PASSED
test_phase2_units.py::TestSplitSpots::test_split_spots_accumulates_multiple_rounds PASSED
test_phase2_units.py::TestSplitActionCounting::test_split_counted_once_per_round PASSED
test_phase2_units.py::TestSplitActionCounting::test_split_not_counted_from_user_action PASSED
test_phase2_units.py::TestSplitRoundEndpoint::test_split_round_endpoint_returns_minimal_response PASSED
test_phase2_units.py::TestSplitRoundEndpoint::test_split_round_endpoint_builds_events_correctly PASSED
test_phase2_units.py::TestSplitRoundEndpoint::test_split_round_endpoint_rejects_single_hand PASSED
test_phase2_units.py::TestSplitRoundEndpoint::test_split_round_endpoint_rejects_too_many_hands PASSED
test_phase2_units.py::TestSplitRoundEndpoint::test_split_round_endpoint_404_for_missing_session PASSED

======================== 16 passed in 0.45s ========================
```

## Option 2: E2E Tests Only (Requires Running Server)

### Terminal 1: Start Backend Server

```bash
cd backend
python main.py
```

**Expected Output**:
```
INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
```

### Terminal 2: Run E2E Tests

```bash
cd backend
python test_e2e.py
```

**Expected Output** (includes Phase 2 tests):
```
============================================================
Phase 1 Blackjack Engine - E2E Test Suite
============================================================

✓ Backend is running
✓ Session created: <session-id>
✓ Listed 1 sessions
✓ Ingested 3 hands
✓ Snapshot retrieved: 3 hands, net=1.0
✓ Listed 4 rule presets
✓ Simulated 100 hands in 0.15s
✓ Empty snapshot handled correctly
✓ Simulated 10000 hands in 2.34s
✓ Session reset successfully
✓ Session deleted successfully

=== Test 11: Split Round Ingest + Snapshot ===
✓ Created session: <session-id>
ℹ Initial: rounds=0, SPLIT count=0
✓ Split round ingested: roundId=<round-id>, hands=3
✓ kpis.rounds incremented: 0 → 1
✓ SPLIT action incremented: 0 → 1
✓ splitSpots row found: {...}
✓ kpis.hands incremented: 0 → 3
✓ Split round E2E test passed

=== Test 12: Multiple Split Spots ===
✓ Multiple split spots tracked correctly: [...]

============================================================
E2E Test Suite Complete
============================================================
```

## Option 3: Both Unit + E2E Tests (Recommended)

### Step 1: Run Unit Tests

```bash
cd backend
pytest test_phase2_units.py -v
```

Wait for all 16 tests to pass.

### Step 2: Start Backend Server

```bash
cd backend
python main.py
```

### Step 3: Run E2E Tests (in another terminal)

```bash
cd backend
python test_e2e.py
```

---

## Test Files

- **Unit Tests**: `backend/test_phase2_units.py` (16 tests)
- **E2E Tests**: `backend/test_e2e.py` (Tests 11–12 are new Phase 2 tests)

## Documentation

- **Testing Guide**: `PHASE_2_TESTING_GUIDE.md` - Comprehensive guide with troubleshooting
- **Completion Summary**: `PHASE_2_TASKS_1_8_1_10_COMPLETE.md` - What was completed and next steps

## Troubleshooting

### Import Errors

```bash
# Ensure backend modules are importable
cd backend
python -c "import stats; import models; print('OK')"
```

### Backend Connection Errors

```bash
# Check if backend is running
curl http://localhost:8000/health

# If not running, start it
cd backend
python main.py
```

### Pytest Not Found

```bash
# Install pytest
pip install pytest

# Verify installation
pytest --version
```

---

## What's Being Tested

### Task 1.8: Normalization + Rounds Counter
- Phase 1 events normalize to splitIndex=0, totalSplitHands=1
- Rounds counter increments when splitIndex==0
- Split round (N hands) increments rounds by 1 only

### Task 1.9: Endpoint Invariants
- Endpoint returns minimal response {success, roundId, handsIngested, ts}
- Events built with correct Phase 2 fields
- Request validation enforces 2–8 hands

### Task 1.10: E2E Split Round + Snapshot
- Full flow: create session → POST split_round → GET snapshot
- kpis.rounds increments by 1
- distributions.actions["SPLIT"] increments by 1
- tables.splitSpots contains (rulesId, originPlayerKey, dealerUpcard) row

---

## Next Steps

After tests pass:
1. Proceed to Task 2: Engine hand resolution (resolve_round function)
2. Implement SPLIT/DOUBLE/SURRENDER mechanics
3. Update simulator to generate Phase 2 actions
4. Add advice endpoint support for Phase 2 parameters

See `PHASE_2_TASKS_1_8_1_10_COMPLETE.md` for full details.
