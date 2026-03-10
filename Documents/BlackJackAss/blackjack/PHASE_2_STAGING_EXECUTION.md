# Phase 2.0 Staging Execution Guide

**Date**: March 9, 2026  
**Status**: READY FOR EXECUTION  
**Estimated Time**: 1-2 hours

---

## Pre-Staging Checklist

Before starting, verify:
- [ ] Staging environment is accessible
- [ ] Staging database is ready
- [ ] Deployment mechanism is ready
- [ ] Monitoring is configured
- [ ] On-call team is notified

---

## Step 1: Deploy to Staging

### Option A: Git Tag + CI/CD Pipeline
```bash
# Tag the release
git tag phase-2.0-staging
git push origin phase-2.0-staging

# Trigger staging deployment via CI/CD
# (Adjust command based on your CI system)
# GitHub Actions: gh workflow run deploy-staging.yml --ref phase-2.0-staging
# GitLab CI: gitlab pipeline trigger --ref phase-2.0-staging
# Jenkins: curl -X POST https://jenkins.example.com/job/deploy-staging/buildWithParameters?ref=phase-2.0-staging
```

### Option B: Manual Deployment
```bash
# Copy code to staging server
scp -r . staging-server:/opt/blackjack/

# SSH into staging server
ssh staging-server

# Install dependencies and start service
cd /opt/blackjack
pip install -r backend/requirements.txt
python backend/main.py
```

### Option C: Docker Compose
```bash
docker-compose -f docker-compose.staging.yml pull
docker-compose -f docker-compose.staging.yml up -d
```

---

## Step 2: Verify Deployment

### 2.1 Check Health Endpoints

```bash
# Set staging URL
export STAGING_URL="https://staging.example.com"

# Check Phase 1 health
curl $STAGING_URL/api/health
# Expected: {"status": "ok"}

# Check Phase 2 health
curl $STAGING_URL/api/phase2/health
# Expected: {"status": "ok"}
```

### 2.2 Verify Phase 1 Unaffected

```bash
# List sessions (Phase 1 endpoint)
curl $STAGING_URL/api/sessions
# Expected: 200 OK, returns list of sessions

# Create test session (Phase 1)
curl -X POST $STAGING_URL/api/sessions \
  -H "Content-Type: application/json" \
  -d '{"session_type": "manual", "rules_id": "basic"}'
# Expected: 200 OK, returns session_id
```

---

## Step 3: Run Pre-Prod Verification Tests

### 3.1 Execute Test Suite

```bash
cd BlackJackAss/blackjack

# Run the 5 pre-prod verification tests
python -m pytest \
  backend/test_backward_compat.py::TestPhase1BackwardCompat::test_phase1_mixed_with_phase2 \
  backend/test_phase2_api_simple.py::TestPhase2Integration::test_rounds_kpi_incremented \
  backend/test_phase2_units.py::TestSplitSpots \
  -xvs
```

### 3.2 Expected Output

```
backend/test_backward_compat.py::TestPhase1BackwardCompat::test_phase1_mixed_with_phase2 PASSED
backend/test_phase2_api_simple.py::TestPhase2Integration::test_rounds_kpi_incremented PASSED
backend/test_phase2_units.py::TestSplitSpots::test_split_spots_empty_for_phase1 PASSED
backend/test_phase2_units.py::TestSplitSpots::test_split_spots_keyed_by_origin_and_dealer PASSED
backend/test_phase2_units.py::TestSplitSpots::test_split_spots_accumulates_multiple_rounds PASSED

Result: 5 passed in 0.76s ✓
```

### 3.3 Capture Results

```bash
# Save test results
python -m pytest \
  backend/test_backward_compat.py::TestPhase1BackwardCompat::test_phase1_mixed_with_phase2 \
  backend/test_phase2_api_simple.py::TestPhase2Integration::test_rounds_kpi_incremented \
  backend/test_phase2_units.py::TestSplitSpots \
  -xvs > /tmp/phase2_staging_tests.log

# Capture in PHASE_2_FINAL_CHECKLIST.md
echo "Staging Test Results: $(date)" >> PHASE_2_FINAL_CHECKLIST.md
cat /tmp/phase2_staging_tests.log >> PHASE_2_FINAL_CHECKLIST.md
```

---

## Step 4: Manual Smoke Test

### 4.1 Create Test Session

```bash
# Create a test session
SESSION_RESPONSE=$(curl -X POST $STAGING_URL/api/sessions \
  -H "Content-Type: application/json" \
  -d '{"session_type": "manual", "rules_id": "basic"}')

# Extract session_id
SESSION_ID=$(echo $SESSION_RESPONSE | jq -r '.session_id')
echo "Session ID: $SESSION_ID"
```

### 4.2 Simulate Phase 2 Round

```bash
# Simulate a round
SIMULATE_RESPONSE=$(curl -X POST $STAGING_URL/api/phase2/sessions/$SESSION_ID/simulate_round \
  -H "Content-Type: application/json" \
  -d '{"num_hands": 5, "casino_label": "staging-test"}')

echo "Simulate Response: $SIMULATE_RESPONSE"
# Expected: {"success": true, "hands_simulated": 5, "snapshot": null}
```

### 4.3 Verify Snapshot

```bash
# Get snapshot
SNAPSHOT=$(curl $STAGING_URL/api/sessions/$SESSION_ID/snapshot)

# Verify rounds KPI
ROUNDS=$(echo $SNAPSHOT | jq '.kpis.rounds')
HANDS=$(echo $SNAPSHOT | jq '.kpis.hands')
SPLIT_SPOTS=$(echo $SNAPSHOT | jq '.tables.splitSpots | length')

echo "Rounds: $ROUNDS"
echo "Hands: $HANDS"
echo "Split Spots: $SPLIT_SPOTS"

# Expected:
# Rounds: >= 5
# Hands: >= 5
# Split Spots: >= 0
```

---

## Step 5: Monitor Staging (1 hour)

### 5.1 Check Logs

```bash
# View application logs
# Docker: docker logs blackjack-staging
# SSH: ssh staging-server tail -f /var/log/blackjack/app.log
# Kubernetes: kubectl logs -n staging deployment/blackjack-staging

# Look for:
# - No error messages
# - No assertion failures
# - No database errors
# - Normal request latencies
```

### 5.2 Monitor Key Metrics

```bash
# Check error rates
# Prometheus: curl 'http://prometheus:9090/api/v1/query?query=rate(http_requests_total{status=~"5.."}[5m])'
# Expected: Error rate < 1%

# Check latency
# Prometheus: curl 'http://prometheus:9090/api/v1/query?query=histogram_quantile(0.95, http_request_duration_seconds)'
# Expected: p95 latency < 500ms

# Check for assertion failures
# grep -i "assertion\|invariant\|contract" /var/log/blackjack/app.log
# Expected: No matches
```

### 5.3 Monitoring Checklist

- [ ] No 5xx errors on Phase 2 endpoints
- [ ] No 4xx errors on Phase 1 endpoints
- [ ] No assertion failures in logs
- [ ] No database errors
- [ ] Latency p95 < 500ms
- [ ] Memory usage stable
- [ ] CPU usage normal

---

## Step 6: Staging Sign-Off

### 6.1 Verification Checklist

- [ ] Deployment successful
- [ ] Phase 1 endpoints working
- [ ] Phase 2 endpoints working
- [ ] Pre-prod tests passing (5/5)
- [ ] Manual smoke test passing
- [ ] Logs clean (no errors)
- [ ] Metrics normal
- [ ] 1-hour monitoring complete

### 6.2 Update Sign-Off Document

```bash
# Update PHASE_2_FINAL_CHECKLIST.md with staging results
cat >> PHASE_2_FINAL_CHECKLIST.md << EOF

## Staging Deployment Sign-Off

**Date**: $(date)
**Status**: ✅ APPROVED FOR PRODUCTION

### Verification Results
- Deployment: ✅ Successful
- Phase 1 Endpoints: ✅ Working
- Phase 2 Endpoints: ✅ Working
- Pre-Prod Tests: ✅ 5/5 Passing
- Manual Smoke Test: ✅ Passing
- Logs: ✅ Clean
- Metrics: ✅ Normal
- Monitoring: ✅ 1 hour complete

### Approved By
- Deployment Engineer: _______________
- Operations Engineer: _______________
- Technical Lead: _______________

### Date
$(date)

EOF
```

---

## Step 7: Proceed to Production

If all staging verification passes:

1. **Notify Team**
   - [ ] Notify deployment team
   - [ ] Notify operations team
   - [ ] Notify on-call team
   - [ ] Notify stakeholders

2. **Tag for Production**
   ```bash
   git tag phase-2.0-prod
   git push origin phase-2.0-prod
   ```

3. **Follow Production Checklist**
   - See PHASE_2_PRODUCTION_CHECKLIST.md
   - Gradual rollout: 10% → 50% → 100%
   - Monitor for 24 hours

---

## Troubleshooting

### Issue: Deployment fails

**Solution**:
1. Check deployment logs
2. Verify staging environment is ready
3. Verify code changes are correct
4. Retry deployment

### Issue: Pre-prod tests fail

**Solution**:
1. Check test output for error message
2. Verify staging environment is accessible
3. Check application logs for errors
4. Review PHASE_2_OPERATIONAL_GUIDE.md for troubleshooting

### Issue: Assertion failures in logs

**Solution**:
1. This indicates a bug in the code
2. Check which assertion failed
3. Review PHASE_2_BUG_FIXES_COMPLETE.md
4. File bug report with logs

### Issue: Performance is slow

**Solution**:
1. Check database performance
2. Check system resources
3. Check for long-running queries
4. Review PHASE_2_OPERATIONAL_GUIDE.md for optimization

---

## Rollback Plan

If staging verification fails:

1. **Disable Phase 2 endpoints**
   ```bash
   git revert phase-2.0-staging
   git push origin main
   ```

2. **Redeploy previous version**
   ```bash
   # Trigger deployment of previous version
   ```

3. **Verify Phase 1 still works**
   ```bash
   curl $STAGING_URL/api/sessions
   ```

4. **Investigate issue**
   - Check logs
   - Review error message
   - File bug report

---

## Next Steps

### If Staging Verification Passes ✓
1. [ ] Complete staging sign-off checklist
2. [ ] Update PHASE_2_FINAL_CHECKLIST.md
3. [ ] Notify team of approval
4. [ ] Schedule production deployment
5. [ ] Follow PHASE_2_PRODUCTION_CHECKLIST.md

### If Staging Verification Fails ✗
1. [ ] Review error message
2. [ ] Check PHASE_2_OPERATIONAL_GUIDE.md for troubleshooting
3. [ ] File bug report with logs
4. [ ] Investigate and fix issue
5. [ ] Retry staging deployment

---

## Support

**Questions?** Check these docs:
- PHASE_2_QUICK_REFERENCE.md (overview)
- PHASE_2_PREPROD_RUNBOOK.md (test execution)
- PHASE_2_OPERATIONAL_GUIDE.md (troubleshooting)
- PHASE_2_DOCUMENTATION_INDEX.md (navigation)

---

**Version**: 2.0.0  
**Status**: READY FOR STAGING EXECUTION  
**Date**: 2026-03-09
