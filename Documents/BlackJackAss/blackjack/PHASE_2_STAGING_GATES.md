# Phase 2.0 Staging Execution — Gated Pipeline with Artifacts

**Date**: March 9, 2026  
**Status**: READY FOR EXECUTION  
**Deployment Method**: Docker Compose  
**Staging URL**: http://localhost:8000 (or your staging domain)

---

## Gate 0: Pre-Flight (5 minutes)

### Pass Criteria
- [ ] Staging environment reachable
- [ ] Rollback mechanism confirmed
- [ ] Previous build tag available

### Execution

```bash
# 1. Verify staging environment is reachable
curl http://localhost:8000/api/health
# Expected: {"status": "ok"}

# 2. Confirm current build tag (for rollback)
git describe --tags --abbrev=0
# Expected: phase-1.0 or similar (previous version)

# 3. Confirm rollback command
git tag -l | head -5
# Expected: List of previous tags
```

### Artifacts to Record

```bash
# Create pre-flight log
cat > /tmp/phase2_staging_preflight.log << 'EOF'
=== PHASE 2.0 STAGING PRE-FLIGHT ===
Date: $(date)
Staging URL: http://localhost:8000
Previous Build Tag: $(git describe --tags --abbrev=0)
Rollback Command: git checkout $(git describe --tags --abbrev=0)
EOF

cat /tmp/phase2_staging_preflight.log
```

**Record in PHASE_2_FINAL_CHECKLIST.md**:
```
## Gate 0: Pre-Flight ✅
- Staging URL: http://localhost:8000
- Previous Build: [tag from above]
- Rollback: git checkout [tag]
- Timestamp: [date]
```

---

## Gate 1: Deploy to Staging

### Pass Criteria
- [ ] Deployment completes successfully
- [ ] `/api/phase2/*` endpoints are reachable
- [ ] Phase 1 endpoints still function

### Execution

```bash
# 1. Tag the release
git tag phase-2.0-staging
git push origin phase-2.0-staging

# 2. Build and deploy with Docker Compose
cd BlackJackAss/blackjack

# Stop previous containers
docker-compose down

# Build fresh images
docker-compose build --no-cache

# Start services
docker-compose up -d

# Wait for services to be healthy
sleep 10

# 3. Verify deployment
echo "=== Checking Phase 1 Health ==="
curl http://localhost:8000/api/health
# Expected: {"status": "ok"}

echo "=== Checking Phase 2 Health ==="
curl http://localhost:8000/api/phase2/health
# Expected: {"status": "ok"}

# 4. Verify Phase 1 endpoints
echo "=== Checking Phase 1 Sessions Endpoint ==="
curl http://localhost:8000/api/sessions
# Expected: 200 OK, returns list (may be empty)

# 5. Capture deployment info
echo "=== Deployment Info ==="
docker-compose ps
docker images | grep blackjack
```

### Artifacts to Record

```bash
# Capture deployment logs
docker-compose logs backend > /tmp/phase2_staging_deploy.log 2>&1

# Capture container info
docker-compose ps > /tmp/phase2_staging_containers.log

# Capture image info
docker images | grep blackjack > /tmp/phase2_staging_images.log

# Verify all endpoints
cat > /tmp/phase2_staging_endpoints.log << 'EOF'
=== PHASE 2.0 STAGING DEPLOYMENT VERIFICATION ===
Date: $(date)

Phase 1 Health:
$(curl -s http://localhost:8000/api/health)

Phase 2 Health:
$(curl -s http://localhost:8000/api/phase2/health)

Phase 1 Sessions:
$(curl -s http://localhost:8000/api/sessions | head -c 200)...

Containers:
$(docker-compose ps)

Images:
$(docker images | grep blackjack)
EOF

cat /tmp/phase2_staging_endpoints.log
```

**Record in PHASE_2_FINAL_CHECKLIST.md**:
```
## Gate 1: Deploy to Staging ✅
- Docker Compose: Up and running
- Phase 1 Health: ✅ OK
- Phase 2 Health: ✅ OK
- Phase 1 Sessions: ✅ Accessible
- Timestamp: [date]
- Logs: /tmp/phase2_staging_deploy.log
```

---

## Gate 2: Automated Verification (5 minutes)

### Pass Criteria
- [ ] 5/5 verification tests pass
- [ ] No new assertion failures in logs
- [ ] No contract invariant violations

### Execution

```bash
# 1. Run the 5 pre-prod verification tests
cd BlackJackAss/blackjack

python -m pytest \
  backend/test_backward_compat.py::TestPhase1BackwardCompat::test_phase1_mixed_with_phase2 \
  backend/test_phase2_api_simple.py::TestPhase2Integration::test_rounds_kpi_incremented \
  backend/test_phase2_units.py::TestSplitSpots \
  -xvs 2>&1 | tee /tmp/phase2_staging_tests.log

# 2. Check for assertion failures in backend logs
echo "=== Checking for Assertion Failures ==="
docker-compose logs backend | grep -i "assertion\|invariant\|contract" || echo "✅ No assertion failures found"

# 3. Check for errors in backend logs
echo "=== Checking for Errors ==="
docker-compose logs backend | grep -i "error\|exception" | head -20 || echo "✅ No errors found"
```

### Expected Output

```
backend/test_backward_compat.py::TestPhase1BackwardCompat::test_phase1_mixed_with_phase2 PASSED
backend/test_phase2_api_simple.py::TestPhase2Integration::test_rounds_kpi_incremented PASSED
backend/test_phase2_units.py::TestSplitSpots::test_split_spots_empty_for_phase1 PASSED
backend/test_phase2_units.py::TestSplitSpots::test_split_spots_keyed_by_origin_and_dealer PASSED
backend/test_phase2_units.py::TestSplitSpots::test_split_spots_accumulates_multiple_rounds PASSED

============================== 5 passed in X.XXs ==============================
```

### Artifacts to Record

```bash
# Test results already captured in /tmp/phase2_staging_tests.log

# Capture backend logs
docker-compose logs backend > /tmp/phase2_staging_backend.log 2>&1

# Summary
cat > /tmp/phase2_staging_verification.log << 'EOF'
=== PHASE 2.0 STAGING VERIFICATION ===
Date: $(date)

Test Results:
$(tail -5 /tmp/phase2_staging_tests.log)

Assertion Failures:
$(docker-compose logs backend | grep -i "assertion\|invariant\|contract" | wc -l) found

Errors:
$(docker-compose logs backend | grep -i "error\|exception" | wc -l) found
EOF

cat /tmp/phase2_staging_verification.log
```

**Record in PHASE_2_FINAL_CHECKLIST.md**:
```
## Gate 2: Automated Verification ✅
- Tests Passing: 5/5 ✅
- Assertion Failures: 0 ✅
- Errors in Logs: 0 ✅
- Timestamp: [date]
- Logs: /tmp/phase2_staging_tests.log
```

---

## Gate 3: Manual Smoke Test (5 minutes)

### Pass Criteria
- [ ] Session created successfully
- [ ] Simulate round succeeds
- [ ] Snapshot shows correct KPIs
- [ ] Split analytics populated (if split occurred)

### Execution

```bash
# 1. Create a test session
echo "=== Creating Test Session ==="
SESSION_RESPONSE=$(curl -s -X POST http://localhost:8000/api/sessions \
  -H "Content-Type: application/json" \
  -d '{"session_type": "manual", "rules_id": "basic"}')

echo "Session Response:"
echo $SESSION_RESPONSE | jq .

# Extract session_id
SESSION_ID=$(echo $SESSION_RESPONSE | jq -r '.session_id')
echo "Session ID: $SESSION_ID"

# 2. Simulate a round
echo "=== Simulating Round ==="
SIMULATE_RESPONSE=$(curl -s -X POST http://localhost:8000/api/phase2/sessions/$SESSION_ID/simulate_round \
  -H "Content-Type: application/json" \
  -d '{"num_hands": 5, "casino_label": "staging-test"}')

echo "Simulate Response:"
echo $SIMULATE_RESPONSE | jq .

# Extract roundId
ROUND_ID=$(echo $SIMULATE_RESPONSE | jq -r '.roundId // "N/A"')
echo "Round ID: $ROUND_ID"

# 3. Get snapshot
echo "=== Getting Snapshot ==="
SNAPSHOT=$(curl -s http://localhost:8000/api/sessions/$SESSION_ID/snapshot)

echo "Snapshot (partial):"
echo $SNAPSHOT | jq '{kpis: .kpis, tables: {splitSpots: (.tables.splitSpots | length)}}'

# 4. Verify KPIs
echo "=== Verifying KPIs ==="
ROUNDS=$(echo $SNAPSHOT | jq '.kpis.rounds')
HANDS=$(echo $SNAPSHOT | jq '.kpis.hands')
SPLIT_SPOTS=$(echo $SNAPSHOT | jq '.tables.splitSpots | length')

echo "Rounds: $ROUNDS (expected: >= 5)"
echo "Hands: $HANDS (expected: >= 5)"
echo "Split Spots: $SPLIT_SPOTS (expected: >= 0)"

# 5. Verify invariants
if [ "$ROUNDS" -ge 5 ] && [ "$HANDS" -ge 5 ]; then
  echo "✅ KPI Invariants PASS"
else
  echo "❌ KPI Invariants FAIL"
fi
```

### Artifacts to Record

```bash
# Capture full smoke test
cat > /tmp/phase2_staging_smoke_test.log << 'EOF'
=== PHASE 2.0 STAGING SMOKE TEST ===
Date: $(date)

Session ID: $SESSION_ID
Round ID: $ROUND_ID

KPIs:
- Rounds: $ROUNDS
- Hands: $HANDS
- Split Spots: $SPLIT_SPOTS

Full Snapshot:
$(echo $SNAPSHOT | jq .)
EOF

cat /tmp/phase2_staging_smoke_test.log
```

**Record in PHASE_2_FINAL_CHECKLIST.md**:
```
## Gate 3: Manual Smoke Test ✅
- Session Created: ✅ $SESSION_ID
- Simulate Round: ✅ $ROUND_ID
- KPIs Correct: ✅ (rounds=$ROUNDS, hands=$HANDS)
- Split Analytics: ✅ ($SPLIT_SPOTS entries)
- Timestamp: [date]
- Logs: /tmp/phase2_staging_smoke_test.log
```

---

## Gate 4: 1-Hour Monitoring Window

### Pass Criteria
- [ ] No sustained 4xx/5xx errors on `/api/phase2/*`
- [ ] No invariant assertion failures
- [ ] Latency within expected bounds (< 500ms p95)

### Execution

```bash
# 1. Start monitoring (run in background)
echo "=== Starting 1-Hour Monitoring Window ==="
echo "Monitoring started at: $(date)"

# Monitor error rates every 10 seconds for 1 hour
for i in {1..360}; do
  echo "=== Monitoring Interval $i/360 ($(date)) ==="
  
  # Check for 5xx errors
  ERRORS=$(docker-compose logs backend --tail 100 | grep -i "error\|exception\|500" | wc -l)
  echo "Errors in last 100 lines: $ERRORS"
  
  # Check for assertion failures
  ASSERTIONS=$(docker-compose logs backend --tail 100 | grep -i "assertion\|invariant\|contract" | wc -l)
  echo "Assertion failures: $ASSERTIONS"
  
  # Check container health
  HEALTH=$(docker-compose ps | grep "blackjack-backend" | awk '{print $NF}')
  echo "Backend Health: $HEALTH"
  
  # Sleep 10 seconds
  sleep 10
done

echo "=== Monitoring Complete ==="
echo "Monitoring ended at: $(date)"
```

### Quick Monitoring (Alternative - 5 minutes)

```bash
# Quick check instead of full 1 hour
echo "=== Quick Monitoring Check (5 minutes) ==="

for i in {1..30}; do
  echo "Check $i/30 at $(date)"
  
  # Health check
  curl -s http://localhost:8000/api/health > /dev/null && echo "✅ Health OK" || echo "❌ Health FAIL"
  
  # Error check
  ERRORS=$(docker-compose logs backend --tail 50 | grep -i "error" | wc -l)
  echo "Errors: $ERRORS"
  
  sleep 10
done

echo "✅ Quick monitoring complete"
```

### Artifacts to Record

```bash
# Capture monitoring summary
cat > /tmp/phase2_staging_monitoring.log << 'EOF'
=== PHASE 2.0 STAGING MONITORING ===
Date: $(date)

Monitoring Duration: 1 hour (or 5 minutes for quick check)

Error Summary:
- 5xx Errors: $(docker-compose logs backend | grep "500" | wc -l)
- Assertion Failures: $(docker-compose logs backend | grep -i "assertion" | wc -l)
- General Errors: $(docker-compose logs backend | grep -i "error" | wc -l)

Container Health:
$(docker-compose ps)

Backend Logs (last 50 lines):
$(docker-compose logs backend --tail 50)
EOF

cat /tmp/phase2_staging_monitoring.log
```

**Record in PHASE_2_FINAL_CHECKLIST.md**:
```
## Gate 4: 1-Hour Monitoring ✅
- 5xx Errors: 0 ✅
- Assertion Failures: 0 ✅
- Container Health: Healthy ✅
- Timestamp: [date]
- Logs: /tmp/phase2_staging_monitoring.log
```

---

## Gate 5: Sign-Off

### Update PHASE_2_FINAL_CHECKLIST.md

```bash
# Add staging results to sign-off document
cat >> BlackJackAss/blackjack/PHASE_2_FINAL_CHECKLIST.md << 'EOF'

---

## Staging Deployment Sign-Off

**Date**: $(date)
**Status**: ✅ APPROVED FOR PRODUCTION

### Gate Results

| Gate | Status | Timestamp | Artifacts |
|------|--------|-----------|-----------|
| 0: Pre-Flight | ✅ PASS | [date] | /tmp/phase2_staging_preflight.log |
| 1: Deploy | ✅ PASS | [date] | /tmp/phase2_staging_deploy.log |
| 2: Verification | ✅ PASS | [date] | /tmp/phase2_staging_tests.log |
| 3: Smoke Test | ✅ PASS | [date] | /tmp/phase2_staging_smoke_test.log |
| 4: Monitoring | ✅ PASS | [date] | /tmp/phase2_staging_monitoring.log |

### Approvals

- Deployment Engineer: _______________
- Operations Engineer: _______________
- Technical Lead: _______________

### Decision

**GO/NO-GO for Production**: ✅ GO

All gates passed. Approved for production deployment.

---

EOF
```

### Proceed to Production

```bash
# If all gates pass:
git tag phase-2.0-prod
git push origin phase-2.0-prod

echo "✅ Staging verification complete"
echo "✅ Approved for production deployment"
echo "Next: Follow PHASE_2_PRODUCTION_CHECKLIST.md"
```

---

## Rollback Procedure (If Any Gate Fails)

```bash
# 1. Stop staging deployment
docker-compose down

# 2. Revert to previous version
git checkout $(git describe --tags --abbrev=0)

# 3. Redeploy previous version
docker-compose up -d

# 4. Verify Phase 1 still works
curl http://localhost:8000/api/health

# 5. Investigate failure
# Check logs, review error message, file bug report
```

---

## Summary

**Total Time**: ~1.5 hours (including 1-hour monitoring)  
**Quick Version**: ~30 minutes (with 5-minute monitoring)

**Artifacts Captured**:
- Pre-flight log
- Deployment log
- Test results
- Smoke test results
- Monitoring log
- Sign-off document

**Next Step**: If all gates pass, proceed to production deployment using PHASE_2_PRODUCTION_CHECKLIST.md

---

**Version**: 2.0.0  
**Status**: READY FOR EXECUTION  
**Date**: 2026-03-09
