# Phase 2.0 Staging Deployment Guide

**Date**: March 9, 2026  
**Status**: READY FOR STAGING DEPLOYMENT  
**Estimated Time**: 1-2 hours

---

## Overview

This guide walks through deploying Phase 2.0 to staging and running verification tests.

---

## Pre-Deployment Checklist

- [x] All tests passing (49/49)
- [x] Pre-prod verification complete (5/5)
- [x] Backward compatibility verified
- [x] Documentation complete
- [ ] Staging environment ready
- [ ] Deployment mechanism identified
- [ ] Monitoring configured

---

## Step 1: Prepare for Staging Deployment

### 1.1 Identify Deployment Mechanism

What's your deployment method?
- [ ] CI/CD pipeline (GitHub Actions, GitLab CI, Jenkins, etc.)
- [ ] Helm chart
- [ ] Terraform
- [ ] Docker Compose
- [ ] Manual deployment
- [ ] Other: _______________

### 1.2 Identify Staging Environment

What's your staging environment?
- [ ] Staging URL: _______________
- [ ] Staging database: _______________
- [ ] Staging API base URL: _______________

### 1.3 Verify Staging Prerequisites

```bash
# Verify staging environment is accessible
curl https://<staging-url>/api/health

# Expected response:
# {"status": "ok"}
```

---

## Step 2: Deploy to Staging

### 2.1 Tag Release

```bash
git tag phase-2.0-staging
git push origin phase-2.0-staging
```

### 2.2 Deploy Code

**Option A: CI/CD Pipeline**
```bash
# Trigger staging deployment via CI/CD
# Example: GitHub Actions
gh workflow run deploy-staging.yml --ref phase-2.0-staging

# Or manually trigger via your CI/CD dashboard
```

**Option B: Helm Chart**
```bash
helm upgrade --install blackjack-staging ./helm/blackjack \
  --namespace staging \
  --values ./helm/values-staging.yaml \
  --set image.tag=phase-2.0-staging
```

**Option C: Docker Compose**
```bash
docker-compose -f docker-compose.staging.yml pull
docker-compose -f docker-compose.staging.yml up -d
```

**Option D: Manual Deployment**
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

### 2.3 Verify Deployment

```bash
# Check health endpoint
curl https://<staging-url>/api/health

# Expected response:
# {"status": "ok"}

# Check Phase 2 endpoints are available
curl https://<staging-url>/api/phase2/health

# Expected response:
# {"status": "ok"}
```

---

## Step 3: Run Staging Verification Tests

### 3.1 Prepare Test Environment

```bash
# Set staging URL
export STAGING_URL="https://<staging-url>"

# Verify connectivity
curl $STAGING_URL/api/health
```

### 3.2 Run Pre-Prod Verification Tests

```bash
cd BlackJackAss/blackjack

# Run the 5 pre-prod verification tests
python -m pytest \
  backend/test_backward_compat.py::TestPhase1BackwardCompat::test_phase1_mixed_with_phase2 \
  backend/test_phase2_api_simple.py::TestPhase2Integration::test_rounds_kpi_incremented \
  backend/test_phase2_units.py::TestSplitSpots \
  -xvs
```

**Expected Output**:
```
backend/test_backward_compat.py::TestPhase1BackwardCompat::test_phase1_mixed_with_phase2 PASSED
backend/test_phase2_api_simple.py::TestPhase2Integration::test_rounds_kpi_incremented PASSED
backend/test_phase2_units.py::TestSplitSpots::test_split_spots_empty_for_phase1 PASSED
backend/test_phase2_units.py::TestSplitSpots::test_split_spots_keyed_by_origin_and_dealer PASSED
backend/test_phase2_units.py::TestSplitSpots::test_split_spots_accumulates_multiple_rounds PASSED

Result: 5 passed in 0.76s ✓
```

### 3.3 Manual Smoke Test (Optional)

```bash
# Create a test session
curl -X POST $STAGING_URL/api/sessions \
  -H "Content-Type: application/json" \
  -d '{"session_type": "manual", "rules_id": "basic"}'

# Expected response:
# {"session_id": "...", "created_at": "...", "session_type": "manual"}

# Save session_id
SESSION_ID="<session_id_from_response>"

# Simulate a round
curl -X POST $STAGING_URL/api/phase2/sessions/$SESSION_ID/simulate_round \
  -H "Content-Type: application/json" \
  -d '{"num_hands": 5, "casino_label": "test"}'

# Expected response:
# {"success": true, "hands_simulated": 5, "snapshot": null}

# Get snapshot
curl $STAGING_URL/api/sessions/$SESSION_ID/snapshot

# Expected response includes:
# {
#   "kpis": {
#     "hands": 5,
#     "rounds": 5,
#     ...
#   },
#   "tables": {
#     "splitSpots": [...],
#     ...
#   }
# }
```

---

## Step 4: Monitor Staging

### 4.1 Check Logs

```bash
# View application logs
# Example: Docker
docker logs blackjack-staging

# Example: Kubernetes
kubectl logs -n staging deployment/blackjack-staging

# Example: SSH
ssh staging-server tail -f /var/log/blackjack/app.log
```

**Look for**:
- No error messages
- No assertion failures
- No database errors
- Normal request latencies

### 4.2 Monitor Key Metrics

```bash
# Check error rates
# Example: Prometheus query
curl 'http://prometheus:9090/api/v1/query?query=rate(http_requests_total{status=~"5.."}[5m])'

# Expected: Error rate should be 0% or very low

# Check latency
# Example: Prometheus query
curl 'http://prometheus:9090/api/v1/query?query=histogram_quantile(0.95, http_request_duration_seconds)'

# Expected: p95 latency < 500ms
```

### 4.3 Monitor for Invariant Failures

```bash
# Search logs for assertion failures
grep -i "assertion\|invariant\|contract" /var/log/blackjack/app.log

# Expected: No matches (no assertion failures)
```

---

## Step 5: Staging Sign-Off Checklist

### 5.1 Functionality Verification

- [ ] Phase 2 endpoints are accessible
- [ ] Pre-prod verification tests pass (5/5)
- [ ] Manual smoke test passes
- [ ] No error messages in logs
- [ ] No assertion failures

### 5.2 Analytics Verification

- [ ] `kpis.rounds` is calculated correctly
- [ ] `kpis.hands` is calculated correctly
- [ ] `tables.splitSpots` is populated correctly
- [ ] Split rounds show correct `splitIndex` values

### 5.3 Backward Compatibility Verification

- [ ] Phase 1 endpoints still work
- [ ] Phase 1 sessions can be created
- [ ] Phase 1 events can be ingested
- [ ] Phase 1 snapshots are correct

### 5.4 Operational Readiness

- [ ] Monitoring is configured
- [ ] Logs are being collected
- [ ] Alerts are configured
- [ ] On-call team has documentation (PHASE_2_OPERATIONAL_GUIDE.md)

### 5.5 Performance Verification

- [ ] Single round latency: < 100ms
- [ ] Batch (100 rounds) latency: < 1s
- [ ] Snapshot query latency: < 500ms
- [ ] No memory leaks

---

## Step 6: Approve for Production

### 6.1 Sign-Off

Once all staging verification passes:

```bash
# Tag for production
git tag phase-2.0-prod
git push origin phase-2.0-prod

# Create release notes
# See PHASE_2_RELEASE_NOTES.md
```

### 6.2 Notify Team

- [ ] Notify deployment team
- [ ] Notify operations team
- [ ] Notify on-call team
- [ ] Notify stakeholders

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
   # Revert to previous version
   git revert phase-2.0-staging
   git push origin main
   ```

2. **Redeploy previous version**
   ```bash
   # Trigger deployment of previous version
   # (same as Step 2.2, but with previous tag)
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
2. [ ] Notify team of approval
3. [ ] Schedule production deployment
4. [ ] Follow PHASE_2_PRODUCTION_CHECKLIST.md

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
**Status**: READY FOR STAGING DEPLOYMENT  
**Date**: 2026-03-09
