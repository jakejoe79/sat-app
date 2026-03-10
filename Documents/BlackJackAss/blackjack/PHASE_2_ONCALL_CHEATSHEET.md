# Phase 2.0 On-Call Cheat Sheet

**Quick Reference for On-Call Engineers**

---

## What Changed

- **New**: Split/double/surrender support
- **Fixed**: Rounds KPI calculation, strategy split validation
- **Backward Compatible**: Phase 1 sessions unaffected

---

## Key Endpoints

```
POST /api/phase2/sessions/{id}/simulate_round
POST /api/phase2/sessions/{id}/simulate
GET  /api/sessions/{id}/snapshot
```

---

## Common Issues & Quick Fixes

### Issue: High error rate on Phase 2 endpoints

**Check**:
```bash
# View logs
docker logs blackjack-prod | grep -i "error\|assertion"

# Check database
SELECT COUNT(*) FROM events WHERE split_index IS NOT NULL;
```

**Fix**:
- If assertion failures: ROLLBACK (bug in code)
- If database errors: Check connection pool
- If timeout: Check batch size (max 10k per request)

---

### Issue: Rounds KPI not incrementing

**Check**:
```bash
# Verify rounds field exists
curl https://api.example.com/api/sessions/{id}/snapshot | jq '.kpis.rounds'

# Should return a number, not null
```

**Fix**:
- If null: Redeploy (missing field in model)
- If wrong value: Check aggregator logic (should count splitIndex==0)

---

### Issue: Split analytics (splitSpots) empty

**Check**:
```bash
# Verify split events are being generated
SELECT COUNT(*) FROM events WHERE split_index > 0;

# Should be > 0 if splits are happening
```

**Fix**:
- If 0: Splits not being generated (check strategy)
- If > 0 but splitSpots empty: Check aggregator (should populate on splitIndex==0)

---

### Issue: Phase 1 sessions broken

**Check**:
```bash
# Verify Phase 1 endpoints still work
curl https://api.example.com/api/sessions

# Should return list of sessions
```

**Fix**:
- If error: Check Phase 1 code (should be unaffected)
- If slow: Check database performance
- If broken: ROLLBACK immediately

---

## Rollback Procedure

```bash
# 1. Disable Phase 2 endpoints
# (Set feature flag or revert code)

# 2. Redeploy previous version
git revert phase-2.0-prod
git push origin main

# 3. Verify Phase 1 still works
curl https://api.example.com/api/sessions

# 4. Notify team
# (Slack, PagerDuty, etc.)
```

**Estimated Time**: < 5 minutes

---

## Monitoring Checklist

**Every 15 minutes**:
- [ ] Error rate on Phase 2 endpoints < 1%
- [ ] Latency p95 < 500ms
- [ ] No assertion failures in logs
- [ ] Database connection pool healthy

**Every hour**:
- [ ] Rounds KPI incrementing correctly
- [ ] Split analytics populating
- [ ] Phase 1 sessions unaffected
- [ ] No memory leaks

---

## Key Metrics to Watch

| Metric | Alert Threshold | Action |
|--------|-----------------|--------|
| Error Rate | > 5% | Check logs, consider rollback |
| Latency p95 | > 1s | Check database, batch size |
| Assertion Failures | Any | ROLLBACK immediately |
| Phase 1 Errors | > 0 | ROLLBACK immediately |

---

## Documentation

**Quick Start**: PHASE_2_QUICK_REFERENCE.md  
**Troubleshooting**: PHASE_2_OPERATIONAL_GUIDE.md  
**Full Details**: PHASE_2_DOCUMENTATION_INDEX.md

---

## Escalation

**Level 1** (You):
- Check logs
- Verify endpoints
- Check database

**Level 2** (Backend Team):
- Review code changes
- Check aggregator logic
- Investigate assertion failures

**Level 3** (Engineering Lead):
- Decide on rollback
- Plan hotfix
- Communicate to stakeholders

---

## Contact

**Slack**: #blackjack-oncall  
**PagerDuty**: Blackjack On-Call  
**Docs**: PHASE_2_OPERATIONAL_GUIDE.md

---

**Version**: 2.0.0 | **Last Updated**: 2026-03-09
