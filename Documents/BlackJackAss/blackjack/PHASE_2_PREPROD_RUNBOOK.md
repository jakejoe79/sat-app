# Phase 2.0 Pre-Production Verification Runbook

**Date**: 2026-03-09  
**Status**: READY TO EXECUTE  
**Estimated Time**: 15-20 minutes

---

## Quick Start

Run this command to execute all pre-prod verification tests:

```bash
cd BlackJackAss/blackjack
python -m pytest \
  backend/test_backward_compat.py::TestPhase1BackwardCompat::test_phase1_mixed_with_phase2 \
  backend/test_phase2_api_simple.py::TestPhase2Integration::test_rounds_kpi_incremented \
  backend/test_phase2_units.py::TestSplitSpots \
  -xvs
```

**Expected Output**: All 3 tests pass ✓

---

## Detailed Verification Steps

### Step 1: Canary Mixed Session Test (5 min)

**Purpose**: Verify Phase 1 and Phase 2 events coexist correctly

```bash
python -m pytest \
  backend/test_backward_compat.py::TestPhase1BackwardCompat::test_phase1_mixed_with_phase2 \
  -xvs
```

**What It Tests**:
- Create session
- Ingest 1 Phase 1 event
- Ingest 2 Phase 2 events (split round)
- Verify snapshot shows correct counts

**Expected Assertions**:
```
✓ kpis.hands == 3 (total hands)
✓ kpis.rounds == 2 (1 Phase 1 + 1 Phase 2)
✓ tables.splitSpots has 1 entry (from split round)
✓ All events share same session
```

**Pass Criteria**: Test completes without assertion errors

---

### Step 2: KPI Increment Verification (5 min)

**Purpose**: Verify rounds KPI increments correctly for split rounds

```bash
python -m pytest \
  backend/test_phase2_api_simple.py::TestPhase2Integration::test_rounds_kpi_incremented \
  -xvs
```

**What It Tests**:
- Simulate 5 rounds
- Verify rounds KPI increments
- Verify hands KPI increments
- Verify relationship: rounds <= hands

**Expected Assertions**:
```
✓ kpis.rounds >= 5 (one per round)
✓ kpis.hands >= 5 (one per hand, including splits)
✓ kpis.rounds <= kpis.hands (always true)
```

**Pass Criteria**: Test completes without assertion errors

---

### Step 3: Split Analytics Verification (5 min)

**Purpose**: Verify splitSpots table only updates on actual splits

```bash
python -m pytest \
  backend/test_phase2_units.py::TestSplitSpots \
  -xvs
```

**What It Tests**:
- Phase 1 events: splitSpots should be empty
- Phase 2 split events: splitSpots should have entries
- Each split round creates exactly one splitSpots entry

**Expected Assertions**:
```
✓ Phase 1 events: splitSpots == []
✓ Phase 2 split events: splitSpots has entries
✓ Each split round creates exactly one splitSpots entry
```

**Pass Criteria**: Test completes without assertion errors

---

## Full Test Suite (Optional, 10 min)

If you want to run the complete Phase 2 test suite:

```bash
python -m pytest \
  backend/test_phase2_api_simple.py \
  backend/test_engine_phase2.py \
  backend/test_simulator_phase2.py \
  backend/test_backward_compat.py \
  -v
```

**Expected Result**: 49 tests passing, 1 skipped, 0 failing

---

## Verification Checklist

After running the tests, verify:

- [ ] All 3 pre-prod tests pass
- [ ] No assertion errors
- [ ] No timeout errors
- [ ] No database errors
- [ ] Snapshot data looks correct
- [ ] KPI values are reasonable

---

## Troubleshooting

### Test Fails: "Could not generate a surrender"
**Status**: EXPECTED (not a failure)
- This is the skipped test (safe limitation)
- Surrender logic is implemented but rarely recommended
- No action needed

### Test Fails: "splitSpots table empty"
**Status**: INVESTIGATE
- Check that split events are being generated
- Verify aggregator is processing split events
- Check logs for errors

### Test Fails: "rounds != count(splitIndex==0)"
**Status**: CRITICAL
- This indicates a bug in the rounds counting logic
- Check backend/stats.py aggregator
- Verify splitIndex is being set correctly

### Test Timeout
**Status**: INVESTIGATE
- Check database performance
- Verify no long-running queries
- Check system resources

---

## Next Steps After Verification

### If All Tests Pass ✓
1. Proceed to production deployment
2. Follow PHASE_2_PRODUCTION_CHECKLIST.md
3. Tag release: `git tag phase-2.0-prod`

### If Any Test Fails ✗
1. Review error message and logs
2. Check PHASE_2_OPERATIONAL_GUIDE.md for troubleshooting
3. File bug report with:
   - Test name
   - Error message
   - Full traceback
   - System info (OS, Python version, etc.)

---

## Performance Baseline

After verification, you should see:
- Single round simulation: 50-100ms
- Batch (100 rounds): 1-2s
- Snapshot query: 500ms

If significantly slower, investigate:
- Database performance
- System resources
- Query optimization

---

## Sign-Off

**Pre-Prod Verification Status**: READY

Once all tests pass, you are cleared for:
- [ ] Staging deployment
- [ ] Production deployment
- [ ] Gradual rollout

---

**Prepared**: 2026-03-09  
**Version**: Phase 2.0  
**Status**: READY FOR EXECUTION
