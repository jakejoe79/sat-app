# Phase 2.0 — Ready for Staging Execution

**Date**: March 9, 2026  
**Status**: ✅ READY FOR MANUAL EXECUTION  
**Version**: 2.0.0

---

## Executive Summary

Phase 2.0 is complete, tested, and ready for staging deployment. All code is production-ready, all tests pass, and comprehensive documentation is in place.

**What's Ready**:
- ✅ Full split/double/surrender implementation
- ✅ Bug A & B fixed and verified
- ✅ 49/49 tests passing
- ✅ 5/5 pre-prod verification tests passing
- ✅ Gated staging pipeline documented
- ✅ Health checks for highest-risk surfaces
- ✅ Rollback procedure documented

---

## Staging Execution Path

### 1. Read the Runbook
Start here: **PHASE_2_STAGING_EXECUTION_RUNBOOK.md**

This document contains:
- Gate 0: Pre-Flight (5 min)
- Gate 1: Deploy (10 min)
- Gate 2: Verification (5 min)
- Gate 3: Smoke Test (5 min)
- Gate 4: Monitoring (5-60 min)
- Gate 5: Sign-Off

### 2. Execute Each Gate
Copy-paste commands from the runbook into your terminal.

**Important**: Do NOT run through an automated agent. This requires:
- Docker Compose to run in background
- Real-time log monitoring
- Interactive health checks

### 3. Record Artifacts
Each gate captures artifacts in `/tmp/`:
- `/tmp/phase2_staging_preflight.log`
- `/tmp/phase2_staging_deploy.log`
- `/tmp/phase2_staging_tests.log`
- `/tmp/phase2_staging_smoke_test.log`
- `/tmp/phase2_staging_monitoring.log`

### 4. Sign-Off
Update `PHASE_2_FINAL_CHECKLIST.md` with results.

### 5. Create Production Tag
**Only after all gates pass**:
```bash
git tag phase-2.0-prod
git push origin phase-2.0-prod
```

---

## Health Check Commands (Highest-Risk Surfaces)

### Phase 1 Health Checks
```bash
# Route wiring
curl http://localhost:8000/api/health

# Sessions endpoint
curl http://localhost:8000/api/sessions

# Create session
curl -X POST http://localhost:8000/api/sessions \
  -H "Content-Type: application/json" \
  -d '{"session_type": "manual", "rules_id": "basic"}'
```

### Phase 2 Health Checks
```bash
# Route wiring
curl http://localhost:8000/api/phase2/health

# Simulate round (ingest)
curl -X POST http://localhost:8000/api/phase2/sessions/$SESSION_ID/simulate_round \
  -H "Content-Type: application/json" \
  -d '{"num_hands": 5, "casino_label": "test"}'

# Snapshot serialization
curl http://localhost:8000/api/sessions/$SESSION_ID/snapshot
```

### Contract Assertion Checks
```bash
# Scan for Phase 2 contract violations
docker-compose logs backend | grep -E "splitIndex|totalSplitHands|roundId|assertion|invariant|contract"

# Expected: No matches (clean logs)
```

---

## Key Guardrails

### Gate 2 & 4: Assertion Failure Scanning
```bash
# Look for these specific contract violations:
docker-compose logs backend | grep -i "splitIndex==0 count"
docker-compose logs backend | grep -i "roundId mismatch"
docker-compose logs backend | grep -i "totalSplitHands mismatch"
docker-compose logs backend | grep -i "assertion\|invariant\|contract"

# Expected: No matches
```

### Rollback Readiness
```bash
# Ensure previous image tag is available
docker images | grep blackjack

# Rollback command (if needed)
git checkout [previous-tag]
docker-compose down
docker-compose up -d
```

---

## Operational Tweaks Applied

✅ **No phase-2.0-prod tag until Gate 5 sign-off is complete**
- Tag created only after all gates pass
- Prevents accidental production deployment

✅ **Gated pipeline with explicit pass/fail criteria**
- Each gate has clear pass criteria
- Artifacts captured at each stage
- Rollback procedure documented

✅ **Health checks for highest-risk surfaces**
- Route wiring (Phase 1 & Phase 2)
- Ingest path (simulate_round)
- Snapshot serialization (KPIs, splitSpots)
- Contract assertions (splitIndex, roundId, totalSplitHands)

---

## Timeline

| Phase | Duration | Status |
|-------|----------|--------|
| Gate 0: Pre-Flight | 5 min | Ready |
| Gate 1: Deploy | 10 min | Ready |
| Gate 2: Verification | 5 min | Ready |
| Gate 3: Smoke Test | 5 min | Ready |
| Gate 4: Monitoring | 5-60 min | Ready |
| Gate 5: Sign-Off | 5 min | Ready |
| **Total** | **35-90 min** | **Ready** |

---

## Next Steps

1. **Read**: PHASE_2_STAGING_EXECUTION_RUNBOOK.md
2. **Execute**: Each gate in sequence
3. **Record**: Artifacts at each stage
4. **Sign-Off**: Update PHASE_2_FINAL_CHECKLIST.md
5. **Tag**: Create phase-2.0-prod (only after sign-off)
6. **Deploy**: Follow PHASE_2_PRODUCTION_CHECKLIST.md

---

## Documentation Index

| Document | Purpose |
|----------|---------|
| PHASE_2_STAGING_EXECUTION_RUNBOOK.md | Gated pipeline with copy-pastable commands |
| PHASE_2_STAGING_GATES.md | Detailed gate descriptions and artifacts |
| PHASE_2_FINAL_CHECKLIST.md | Sign-off document |
| PHASE_2_PRODUCTION_CHECKLIST.md | Production deployment guide |
| PHASE_2_OPERATIONAL_GUIDE.md | Operations & monitoring |
| PHASE_2_ONCALL_CHEATSHEET.md | On-call quick reference |

---

## Success Criteria

- [x] All tests passing (49/49)
- [x] Pre-prod verification complete (5/5)
- [x] Gated pipeline documented
- [x] Health checks defined
- [x] Rollback procedure documented
- [x] Artifacts capture plan in place
- [x] Sign-off process defined
- [x] Production tag deferred until sign-off

---

## Contact & Support

**Questions?** Check these docs:
- PHASE_2_STAGING_EXECUTION_RUNBOOK.md (commands)
- PHASE_2_OPERATIONAL_GUIDE.md (troubleshooting)
- PHASE_2_ONCALL_CHEATSHEET.md (quick reference)

**Issues?** File bug report with:
- Gate number
- Error message
- Full logs
- System info

---

**Version**: 2.0.0  
**Status**: READY FOR STAGING EXECUTION  
**Date**: 2026-03-09

---

## Ready to Begin?

Start with: **PHASE_2_STAGING_EXECUTION_RUNBOOK.md**

All commands are copy-pastable. Execute each gate in sequence. Record artifacts. Sign-off when complete.

**Estimated Time**: 35-90 minutes (depending on monitoring duration)

**Next**: Production deployment via PHASE_2_PRODUCTION_CHECKLIST.md
