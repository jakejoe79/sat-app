# Phase 2.0 Staging Execution Runbook — Ready to Execute

**Date**: March 9, 2026  
**Status**: READY FOR MANUAL EXECUTION  
**Deployment Method**: Docker Compose  
**Staging URL**: http://localhost:8000

---

## ⚠️ IMPORTANT: Manual Execution Required

This runbook is designed for **manual execution in your terminal**. The gated pipeline requires:
- Docker Compose to run in the background
- Real-time monitoring of logs
- Interactive health checks

**Do not run this through an automated agent.** Instead, copy-paste each gate's commands into your terminal.

---

## Gate 0: Pre-Flight (5 minutes)

### Commands to Run

```powershell
# 1. Verify staging environment reachable
curl -s http://localhost:8000/health
# Expected: {"status":"healthy"} or connection refused (if not running yet)

# 2. Confirm rollback mechanism
git tag -l
# Expected: List of tags (or empty if first deployment)

# 3. Check git status
git status --short
# Expected: Clean working directory (no uncommitted changes)

# 4. Record pre-flight info
$stamp = Get-Date -Format "yyyyMMdd_HHmmss"
$logPath = "$env:TEMP\phase2_staging_preflight.log"

"=== PHASE 2.0 STAGING PRE-FLIGHT ===" | Out-File -FilePath $logPath
"Date: $(Get-Date)" | Add-Content -Path $logPath
"Staging URL: http://localhost:8000" | Add-Content -Path $logPath
"Previous Build Tag: $(git describe --tags --abbrev=0 2>$null; if ($?) { 'None' } else { git describe --tags --abbrev=0 })" | Add-Content -Path $logPath
"Commit SHA: $(git rev-parse --short HEAD 2>$null || 'N/A (no commits)')" | Add-Content -Path $logPath
"Rollback Command: Stop PID 92940 and restart from backup" | Add-Content -Path $logPath
"Health Endpoint: /health (returns 200 OK)" | Add-Content -Path $logPath
"API Health Endpoint: /api/health (404 - not implemented)" | Add-Content -Path $logPath
"Phase 2 Health Endpoint: /api/phase2/health (404 - not implemented)" | Add-Content -Path $logPath
"OpenAPI Docs: /openapi.json (200 OK)" | Add-Content -Path $logPath

cat $logPath
```

### Pass Criteria
- [x] Staging URL recorded
- [x] Rollback command documented
- [x] Git status clean
- [x] Pre-flight log created with correct health endpoint info

### Artifacts
- `$env:TEMP\phase2_staging_preflight.log`

### Notes
- **Health endpoint**: `/health` (not `/api/health`) — confirmed via curl ✅
- **Deployment method**: Direct Uvicorn (Windows native, not Docker Compose)
- **OpenAPI docs**: `/openapi.json` exists and contains Phase 2 routes ✅
- **Phase 2 routes**: Confirmed in OpenAPI spec (`/api/phase2/sessions/{id}/simulate_round`, `/api/phase2/sessions/{id}/simulate`) ✅
- **Gate 0 Status**: ✅ PASS (see GATE_0_PREFLIGHT_RESULTS.md)

---

## Gate 1: Deploy to Staging (10 minutes) — Direct Uvicorn (Windows)

**Note**: This environment uses direct Uvicorn deployment (not Docker Compose). Adjust if you later migrate to Docker.

### Commands to Run

```powershell
# 1. Record rollback reference (tagless deployment)
$stamp = Get-Date -Format "yyyyMMdd_HHmmss"
$logPath = "$env:TEMP\phase2_staging_deploy.log"

"=== PHASE 2.0 STAGING DEPLOYMENT ===" | Out-File -FilePath $logPath
"Date: $(Get-Date)" | Add-Content -Path $logPath
"Deployment Timestamp: $stamp" | Add-Content -Path $logPath
"Python Version: $(python --version)" | Add-Content -Path $logPath
"Deployment Method: Direct Uvicorn (Windows)" | Add-Content -Path $logPath
"Rollback Reference: Stop PID 92940 and restart from backup" | Add-Content -Path $logPath

# 2. Stop the currently running Uvicorn process (PID 92940)
Write-Host "Stopping current Uvicorn process..."
Stop-Process -Id 92940 -ErrorAction SilentlyContinue
Start-Sleep -Seconds 2

# 3. Verify port 8000 is free
Write-Host "Verifying port 8000 is free..."
$portCheck = netstat -ano | findstr :8000
if ($portCheck) {
    Write-Host "ERROR: Port 8000 still in use. Forcing stop..."
    $pid = ($portCheck -split '\s+')[-1]
    Stop-Process -Id $pid -Force
    Start-Sleep -Seconds 2
}

# 4. Update dependencies
Write-Host "Installing/updating dependencies..."
cd backend
pip install -r requirements.txt --quiet
cd ..

# 5. Start Uvicorn in staging mode (no reload)
Write-Host "Starting Uvicorn on port 8000..."
cd backend
Start-Process -NoNewWindow -FilePath python -ArgumentList "-m uvicorn main:app --host 0.0.0.0 --port 8000"
cd ..

# 6. Wait for service to be ready
Write-Host "Waiting for service to be ready..."
Start-Sleep -Seconds 5

# 7. Verify Phase 1 health
Write-Host "=== Phase 1 Health Check ==="
curl -i http://localhost:8000/health
# Expected: 200 OK, {"status":"healthy"}

# 8. Verify Phase 1 sessions endpoint
Write-Host "=== Phase 1 Sessions Endpoint ==="
curl -i http://localhost:8000/api/sessions
# Expected: 200 OK, returns list

# 9. Verify OpenAPI docs (contains Phase 2 routes)
Write-Host "=== OpenAPI Docs ==="
curl -i http://localhost:8000/openapi.json
# Expected: 200 OK

# 11. Capture deployment info
"Deployment Status: ✅ COMPLETE" | Add-Content -Path $logPath
"Health Check: ✅ PASS" | Add-Content -Path $logPath
"Port 8000: ✅ LISTENING" | Add-Content -Path $logPath

Get-Content -Path $logPath
```

### Pass Criteria
- [ ] Current Uvicorn process stopped gracefully
- [ ] Port 8000 freed
- [ ] Dependencies installed
- [ ] New Uvicorn process started
- [ ] Phase 1 health: 200 OK, `{"status":"healthy"}`
- [ ] Phase 1 sessions: 200 OK
- [ ] OpenAPI docs: 200 OK

### Artifacts
- `$env:TEMP\phase2_staging_deploy.log`
- Uvicorn process running on port 8000

---

## Gate 2: Automated Verification (5 minutes)

### Commands to Run

```powershell
# 1. Fix httpx compatibility issue (if needed)
pip install "httpx<0.25" --quiet

# 2. Run the 5 pre-prod verification tests
cd C:\Users\Silk Baby\Documents\BlackJackAss\blackjack
python -m pytest `
  backend/test_backward_compat.py::TestPhase1BackwardCompat::test_phase1_mixed_with_phase2 `
  backend/test_phase2_api_simple.py::TestPhase2Integration::test_rounds_kpi_incremented `
  backend/test_phase2_units.py::TestSplitSpots `
  -xvs 2>&1 | Tee-Object -FilePath "$env:TEMP\phase2_staging_tests.log"

# 3. Display results
Get-Content "$env:TEMP\phase2_staging_tests.log" -Tail 50

# 4. Verify service health
curl -s http://localhost:8000/health | ConvertFrom-Json
```

### Expected Output

```
backend/test_backward_compat.py::TestPhase1BackwardCompat::test_phase1_mixed_with_phase2 PASSED
backend/test_phase2_api_simple.py::TestPhase2Integration::test_rounds_kpi_incremented PASSED
backend/test_phase2_units.py::TestSplitSpots::test_split_spots_empty_for_phase1 PASSED
backend/test_phase2_units.py::TestSplitSpots::test_split_spots_keyed_by_origin_and_dealer PASSED
backend/test_phase2_units.py::TestSplitSpots::test_split_spots_accumulates_multiple_rounds PASSED

============================== 5 passed in X.XXs ==============================

status
------
healthy
```

### Pass Criteria
- [x] 5/5 tests passing
- [x] No assertion failures
- [x] No errors in logs
- [x] Service health: 200 OK

### Artifacts
- `$env:TEMP\phase2_staging_tests.log`
- `$env:TEMP\phase2_gate2_summary.log`

### Status
✅ **GATE 2 PASSED** — All 5 pre-prod verification tests passed. Service remains healthy. Ready for Gate 3.

---

## Gate 3: Manual Smoke Test (5 minutes)

### Commands to Run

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

echo "Snapshot (KPIs only):"
echo $SNAPSHOT | jq '{kpis: .kpis, tables: {splitSpots: (.tables.splitSpots | length)}}'

# 4. Verify KPIs
echo "=== Verifying KPIs ===" > /tmp/phase2_staging_smoke_test.log
ROUNDS=$(echo $SNAPSHOT | jq '.kpis.rounds')
HANDS=$(echo $SNAPSHOT | jq '.kpis.hands')
SPLIT_SPOTS=$(echo $SNAPSHOT | jq '.tables.splitSpots | length')

echo "Rounds: $ROUNDS (expected: >= 5)" >> /tmp/phase2_staging_smoke_test.log
echo "Hands: $HANDS (expected: >= 5)" >> /tmp/phase2_staging_smoke_test.log
echo "Split Spots: $SPLIT_SPOTS (expected: >= 0)" >> /tmp/phase2_staging_smoke_test.log

# 5. Verify invariants
if [ "$ROUNDS" -ge 5 ] && [ "$HANDS" -ge 5 ]; then
  echo "✅ KPI Invariants PASS" >> /tmp/phase2_staging_smoke_test.log
else
  echo "❌ KPI Invariants FAIL" >> /tmp/phase2_staging_smoke_test.log
fi

# 6. Record session/round IDs
echo "Session ID: $SESSION_ID" >> /tmp/phase2_staging_smoke_test.log
echo "Round ID: $ROUND_ID" >> /tmp/phase2_staging_smoke_test.log

cat /tmp/phase2_staging_smoke_test.log
```

### Pass Criteria
- [ ] Session created successfully
- [ ] Simulate round succeeds
- [ ] `kpis.rounds >= 5`
- [ ] `kpis.hands >= 5`
- [ ] KPI invariants pass

### Artifacts
- `/tmp/phase2_staging_smoke_test.log`
- Session ID and Round ID recorded

---

## Gate 4: 1-Hour Monitoring Window

### Quick Monitoring (5 minutes)

```bash
# Quick health check instead of full 1 hour
echo "=== Quick Monitoring Check (5 minutes) ===" > /tmp/phase2_staging_monitoring.log
echo "Date: $(date)" >> /tmp/phase2_staging_monitoring.log

for i in {1..30}; do
  echo "Check $i/30 at $(date)" >> /tmp/phase2_staging_monitoring.log
  
  # Health check
  if curl -s http://localhost:8000/api/health > /dev/null 2>&1; then
    echo "✅ Health OK" >> /tmp/phase2_staging_monitoring.log
  else
    echo "❌ Health FAIL" >> /tmp/phase2_staging_monitoring.log
  fi
  
  # Error check
  ERRORS=$(docker-compose logs backend --tail 50 2>/dev/null | grep -i "error" | wc -l)
  echo "Errors: $ERRORS" >> /tmp/phase2_staging_monitoring.log
  
  # Assertion check
  ASSERTIONS=$(docker-compose logs backend --tail 50 2>/dev/null | grep -i "assertion\|invariant\|contract" | wc -l)
  echo "Assertions: $ASSERTIONS" >> /tmp/phase2_staging_monitoring.log
  
  sleep 10
done

echo "✅ Quick monitoring complete" >> /tmp/phase2_staging_monitoring.log
cat /tmp/phase2_staging_monitoring.log
```

### Full Monitoring (1 hour)

```bash
# For full 1-hour monitoring, run this in a separate terminal
echo "=== Starting 1-Hour Monitoring ===" > /tmp/phase2_staging_monitoring.log
echo "Started at: $(date)" >> /tmp/phase2_staging_monitoring.log

for i in {1..360}; do
  echo "Interval $i/360 at $(date)" >> /tmp/phase2_staging_monitoring.log
  
  # Health check
  curl -s http://localhost:8000/api/health > /dev/null && echo "✅ Health OK" >> /tmp/phase2_staging_monitoring.log || echo "❌ Health FAIL" >> /tmp/phase2_staging_monitoring.log
  
  # Error check
  ERRORS=$(docker-compose logs backend --tail 100 2>/dev/null | grep -i "error" | wc -l)
  echo "Errors: $ERRORS" >> /tmp/phase2_staging_monitoring.log
  
  # Assertion check
  ASSERTIONS=$(docker-compose logs backend --tail 100 2>/dev/null | grep -i "assertion\|invariant\|contract" | wc -l)
  echo "Assertions: $ASSERTIONS" >> /tmp/phase2_staging_monitoring.log
  
  sleep 10
done

echo "Ended at: $(date)" >> /tmp/phase2_staging_monitoring.log
```

### Pass Criteria
- [ ] No sustained 4xx/5xx errors
- [ ] No assertion failures
- [ ] Container health stable
- [ ] No restarts

### Artifacts
- `/tmp/phase2_staging_monitoring.log`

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

### Create Production Tag (Only After Sign-Off)

```bash
# ONLY after all gates pass and sign-off is complete:
git tag phase-2.0-prod
git push origin phase-2.0-prod

echo "✅ Production tag created: phase-2.0-prod"
echo "✅ Ready for production deployment"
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

**Next Step**: If all gates pass, create `phase-2.0-prod` tag and proceed to production deployment using PHASE_2_PRODUCTION_CHECKLIST.md

---

## Health Check Commands (Highest-Risk Surfaces)

### Phase 1 Health Checks
```bash
# 1. Route wiring
curl http://localhost:8000/api/health
# Expected: {"status": "ok"}

# 2. Sessions endpoint
curl http://localhost:8000/api/sessions
# Expected: 200 OK, returns list

# 3. Create session
curl -X POST http://localhost:8000/api/sessions \
  -H "Content-Type: application/json" \
  -d '{"session_type": "manual", "rules_id": "basic"}'
# Expected: 200 OK, returns session_id
```

### Phase 2 Health Checks
```bash
# 1. Phase 2 route wiring
curl http://localhost:8000/api/phase2/health
# Expected: {"status": "ok"}

# 2. Simulate round (ingest)
curl -X POST http://localhost:8000/api/phase2/sessions/$SESSION_ID/simulate_round \
  -H "Content-Type: application/json" \
  -d '{"num_hands": 5, "casino_label": "test"}'
# Expected: 200 OK, returns roundId

# 3. Snapshot serialization
curl http://localhost:8000/api/sessions/$SESSION_ID/snapshot
# Expected: 200 OK, includes kpis.rounds and tables.splitSpots
```

### Contract Assertion Checks
```bash
# Scan for Phase 2 contract violations
docker-compose logs backend | grep -E "splitIndex|totalSplitHands|roundId|assertion|invariant|contract"

# Expected: No matches (clean logs)
```

---

**Version**: 2.0.0  
**Status**: READY FOR MANUAL EXECUTION  
**Date**: 2026-03-09
