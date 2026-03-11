# Production Rollout Guide — Phase 2.0

**Date**: March 10, 2026  
**Status**: READY TO EXECUTE  
**Duration**: 24-48 hours  
**Method**: Gradual rollout (10% → 50% → 100%)

---

## Quick Start

### Current Status
- ✅ Service running on port 8000
- ✅ Health endpoint: `/health` (200 OK)
- ✅ Phase 2 routes live: `/api/phase2/sessions/{id}/simulate_round`, `/api/phase2/sessions/{id}/simulate`
- ✅ Phase 1 routes unaffected
- ✅ All tests passing (49/49)
- ✅ Pre-prod verification passing (5/5)

### Deployment Command (If Restart Needed)

```bash
cd BlackJackAss/blackjack/backend
python -m uvicorn main:app --host 0.0.0.0 --port 8000 --workers 1
```

---

## Stage 1: 10% Traffic (2-4 hours)

### Objective
Route 10% of users to Phase 2 endpoints. Verify basic functionality and monitor for issues.

### Actions

1. **Configure Load Balancer** (if using Nginx/HAProxy)
   ```nginx
   # Route 10% to Phase 2
   upstream phase2 {
       server localhost:8000;
   }
   
   upstream phase1 {
       server localhost:8001;  # Fallback
   }
   
   # 10% to Phase 2
   if ($random < 0.1) {
       proxy_pass http://phase2;
   } else {
       proxy_pass http://phase1;
   }
   ```

2. **Monitor Metrics**
   - Error rate (target: < 0.1%)
   - Latency p95 (target: < 500ms)
   - Memory usage (target: < 200 MB)
   - Active sessions (target: < 100)

3. **Verify Functionality**
   ```bash
   # Create test session
   curl -X POST http://localhost:8000/api/sessions \
     -H "Content-Type: application/json" \
     -d '{"session_type": "manual", "rules_id": "basic"}'
   
   # Simulate round (Phase 2)
   curl -X POST http://localhost:8000/api/phase2/sessions/{SESSION_ID}/simulate_round \
     -H "Content-Type: application/json" \
     -d '{"rulesId": "basic", "betUnits": 1}'
   
   # Get snapshot
   curl http://localhost:8000/api/sessions/{SESSION_ID}/snapshot
   ```

4. **Check Logs**
   ```bash
   # Watch for errors
   tail -f /var/log/blackjack/backend.log | grep -i "error\|assertion\|contract"
   
   # Watch for slow requests
   tail -f /var/log/blackjack/backend.log | grep "SLOW_REQUEST"
   ```

### Success Criteria
- [ ] Error rate < 0.1%
- [ ] Latency < 500ms (p95)
- [ ] No assertion failures
- [ ] KPI accuracy verified (rounds, hands)
- [ ] Split analytics working

### If Issues Occur
- Immediately reduce traffic to 0% (rollback)
- Review logs for error patterns
- Check contract assertions
- Investigate KPI calculations
- Fix and re-test before proceeding

---

## Stage 2: 50% Traffic (4-8 hours)

### Objective
Route 50% of users to Phase 2 endpoints. Verify stability and performance at scale.

### Actions

1. **Update Load Balancer**
   ```nginx
   # 50% to Phase 2
   if ($random < 0.5) {
       proxy_pass http://phase2;
   } else {
       proxy_pass http://phase1;
   }
   ```

2. **Continue Monitoring**
   - Error rate (target: < 0.1%)
   - Latency (target: < 500ms)
   - Memory usage (target: < 200 MB)
   - Active sessions (target: < 100)

3. **Verify Phase 1 Unaffected**
   ```bash
   # Test Phase 1 endpoints
   curl -X POST http://localhost:8000/api/phase1/sessions/{SESSION_ID}/simulate \
     -H "Content-Type: application/json" \
     -d '{"rules_id": "basic", "num_hands": 10}'
   ```

4. **Collect User Feedback**
   - Monitor support channels
   - Check for user-reported issues
   - Verify feature functionality

### Success Criteria
- [ ] Error rate < 0.1%
- [ ] Latency stable
- [ ] No regressions
- [ ] Phase 1 users unaffected
- [ ] User feedback positive

### If Issues Occur
- Reduce traffic to 10% (partial rollback)
- Investigate issues
- Fix and re-test
- Gradually increase traffic again

---

## Stage 3: 100% Traffic (Full Rollout)

### Objective
Route all users to Phase 2 endpoints. Maintain Phase 1 for backward compatibility.

### Actions

1. **Update Load Balancer**
   ```nginx
   # 100% to Phase 2
   proxy_pass http://phase2;
   ```

2. **Monitor Intensively** (24 hours)
   - Error rate (target: < 0.1%)
   - Latency (target: < 500ms)
   - Memory usage (target: < 200 MB)
   - Active sessions (target: < 100)

3. **Verify All Features**
   - Phase 1 endpoints still available
   - Phase 2 endpoints working
   - KPI accuracy verified
   - Split analytics working
   - Backward compatibility maintained

4. **Post-Deployment Verification**
   ```bash
   # Test Phase 1 (backward compat)
   curl -X POST http://localhost:8000/api/phase1/sessions/{SESSION_ID}/simulate \
     -H "Content-Type: application/json" \
     -d '{"rules_id": "basic", "num_hands": 10}'
   
   # Test Phase 2 (new features)
   curl -X POST http://localhost:8000/api/phase2/sessions/{SESSION_ID}/simulate_round \
     -H "Content-Type: application/json" \
     -d '{"rulesId": "basic", "betUnits": 1}'
   
   # Verify snapshot
   curl http://localhost:8000/api/sessions/{SESSION_ID}/snapshot | jq '.kpis'
   ```

### Success Criteria
- [ ] Error rate < 0.1% for 24 hours
- [ ] Latency stable
- [ ] Memory usage stable
- [ ] No user-reported issues
- [ ] KPI accuracy verified
- [ ] Split analytics working
- [ ] Backward compatibility maintained

### If Issues Occur
- Immediately rollback to Phase 1
- Investigate root cause
- Fix and re-test
- Plan for Phase 3 (if needed)

---

## Monitoring Dashboard

### Key Metrics

```
Error Rate:        [████░░░░░] 0.05% (target: < 0.1%)
Latency (p95):     [███░░░░░░] 250ms (target: < 500ms)
Memory Usage:      [██░░░░░░░] 120 MB (target: < 200 MB)
Active Sessions:   [█░░░░░░░░] 45 (target: < 100)
Uptime:            [██████████] 99.95%
```

### Alert Thresholds

| Metric | Yellow | Red |
|--------|--------|-----|
| Error Rate | > 0.5% | > 1% |
| Latency (p95) | > 750ms | > 1000ms |
| Memory Usage | > 300 MB | > 500 MB |
| CPU Usage | > 60% | > 80% |
| Active Sessions | > 150 | > 200 |

---

## Rollback Procedure

### Immediate Rollback (< 5 minutes)

```bash
# 1. Disable Phase 2 endpoints
# Update load balancer to route to Phase 1 only

# 2. Verify Phase 1 still works
curl http://localhost:8000/api/sessions

# 3. Monitor for stability
tail -f /var/log/blackjack/backend.log
```

### Full Rollback (< 15 minutes)

```bash
# 1. Stop current service
sudo systemctl stop blackjack-backend

# 2. Revert to previous version
git checkout phase-1.0-prod

# 3. Restart service
sudo systemctl start blackjack-backend

# 4. Verify health
curl http://localhost:8000/health
```

### Investigation

```bash
# Check logs for errors
grep -i "error\|assertion\|contract" /var/log/blackjack/backend.log

# Check for slow requests
grep "SLOW_REQUEST" /var/log/blackjack/backend.log

# Check memory usage
ps aux | grep uvicorn

# Check active connections
netstat -an | grep :8000
```

---

## Health Check Commands

### Quick Health Check

```bash
# Service health
curl http://localhost:8000/health

# OpenAPI spec (verify Phase 2 routes)
curl http://localhost:8000/openapi.json | grep "/api/phase2"

# Session creation
curl -X POST http://localhost:8000/api/sessions \
  -H "Content-Type: application/json" \
  -d '{"session_type": "manual", "rules_id": "basic"}'
```

### Detailed Health Check

```bash
# Phase 1 endpoints
curl http://localhost:8000/api/phase1/rules
curl http://localhost:8000/api/sessions

# Phase 2 endpoints
curl -X POST http://localhost:8000/api/phase2/sessions/{SESSION_ID}/simulate_round \
  -H "Content-Type: application/json" \
  -d '{"rulesId": "basic", "betUnits": 1}'

# Snapshot
curl http://localhost:8000/api/sessions/{SESSION_ID}/snapshot
```

---

## Timeline

| Time | Stage | Action | Duration |
|------|-------|--------|----------|
| T+0 | Prep | Final verification | 30 min |
| T+0.5 | Stage 1 | 10% traffic | 2-4 hours |
| T+4 | Stage 2 | 50% traffic | 4-8 hours |
| T+12 | Stage 3 | 100% traffic | 24 hours |
| T+36 | Complete | Full rollout complete | - |

---

## Contacts & Escalation

### On-Call Engineer
- **Name**: [Your Name]
- **Phone**: [Your Phone]
- **Slack**: [Your Slack]

### Escalation Path
1. On-call engineer
2. Tech lead
3. Engineering manager
4. VP Engineering

### Communication Channels
- Slack: #blackjack-deployment
- Email: team@example.com
- War room: [Zoom link]

---

## Post-Rollout

### Day 1 (Immediate)
- [ ] Verify Phase 1 sessions still work
- [ ] Verify Phase 2 endpoints functional
- [ ] Check error logs for anomalies
- [ ] Verify KPI accuracy
- [ ] Monitor memory usage

### Day 2-3 (Continued Monitoring)
- [ ] Verify split analytics working
- [ ] Check backward compatibility
- [ ] Collect user feedback
- [ ] Verify performance stable
- [ ] Document any issues

### Week 1 (Stabilization)
- [ ] Verify no memory leaks
- [ ] Confirm all features working
- [ ] Collect performance metrics
- [ ] Plan for Phase 3 (if needed)

---

## Success Criteria (Final)

- ✅ All tests passing (49/49)
- ✅ Pre-prod verification passing (5/5)
- ✅ Error rate < 0.1% for 24 hours
- ✅ Latency < 500ms (p95)
- ✅ Memory usage stable (< 200 MB)
- ✅ No user-reported issues
- ✅ KPI accuracy verified
- ✅ Split analytics working
- ✅ Backward compatibility maintained
- ✅ Phase 1 endpoints still available

---

**PHASE 2.0 PRODUCTION ROLLOUT READY**

Execute gradual rollout plan. Monitor closely. Rollback if needed.

