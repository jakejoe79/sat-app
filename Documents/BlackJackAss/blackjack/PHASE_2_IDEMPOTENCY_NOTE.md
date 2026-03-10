# Phase 2.0 Idempotency Note

**Date**: March 9, 2026  
**Status**: DOCUMENTED FOR PHASE 2.0 & PHASE 2.1 PLANNING

---

## Current Behavior (Phase 2.0)

### Retry Behavior
- Each call to `/api/phase2/sessions/{id}/simulate_round` generates a new `roundId`
- If a client retries on timeout, a duplicate round is created
- Both rounds are ingested and counted separately

### Why This Is Safe for 2.0
1. **Duplicates are counted correctly**: Each round is a valid, independent event
2. **No data loss**: Both rounds are preserved and queryable
3. **Analytics still accurate**: Rounds KPI counts both (correct behavior)
4. **Client-side concern**: Retry logic should be idempotent (client responsibility)

### Example Scenario
```
Client calls: POST /api/phase2/sessions/123/simulate_round
Server generates: roundId = "abc123"
Response times out (client doesn't receive it)

Client retries: POST /api/phase2/sessions/123/simulate_round
Server generates: roundId = "def456" (different ID)
Response succeeds

Result: Session 123 has 2 rounds (abc123 and def456)
Both are valid, both are counted
```

---

## Recommendation for Phase 2.0

**ACCEPT AS-IS** ✅

**Rationale**:
- Duplicate detection requires idempotency keys or request deduplication
- This is a client-side concern (retry logic should be idempotent)
- Current behavior is safe: duplicates are counted correctly
- Can be added in Phase 2.1 if needed
- No functional risk

---

## Future Enhancement (Phase 2.1)

### Idempotency Key Support

Add optional `Idempotency-Key` header to prevent duplicate rounds:

```python
@router.post("/sessions/{session_id}/simulate_round")
async def simulate_round(
    session_id: str, 
    req: SimulateRoundRequest,
    idempotency_key: Optional[str] = Header(None)
):
    # If idempotency_key provided, check cache
    if idempotency_key:
        cached = await cache.get(f"idempotency:{idempotency_key}")
        if cached:
            return cached  # Return cached response
    
    # Generate round
    events = sim.generate_round(...)
    response = {"success": true, "roundId": ..., ...}
    
    # Cache response if idempotency_key provided
    if idempotency_key:
        await cache.set(f"idempotency:{idempotency_key}", response, ttl=3600)
    
    return response
```

### Client Usage (Phase 2.1+)

```python
import uuid

# Generate unique idempotency key
idempotency_key = str(uuid.uuid4())

# First call
response = requests.post(
    f"https://api.example.com/api/phase2/sessions/{session_id}/simulate_round",
    json={"num_hands": 5},
    headers={"Idempotency-Key": idempotency_key}
)

# Retry with same key (returns cached response)
response = requests.post(
    f"https://api.example.com/api/phase2/sessions/{session_id}/simulate_round",
    json={"num_hands": 5},
    headers={"Idempotency-Key": idempotency_key}
)

# Result: Same roundId returned both times
```

---

## Implementation Checklist (Phase 2.1)

- [ ] Add `Idempotency-Key` header support to `/api/phase2/sessions/{id}/simulate_round`
- [ ] Add cache layer (Redis or in-memory)
- [ ] Set TTL for cached responses (e.g., 1 hour)
- [ ] Document idempotency behavior in API docs
- [ ] Add tests for idempotency key handling
- [ ] Update client libraries to use idempotency keys
- [ ] Monitor for duplicate rounds in production
- [ ] Add metrics for cache hits/misses

---

## Monitoring (Phase 2.0)

### Metrics to Track
- Duplicate rounds per session (should be rare)
- Retry rate on `/api/phase2/sessions/{id}/simulate_round`
- Timeout rate on `/api/phase2/sessions/{id}/simulate_round`

### Alert Thresholds
- Duplicate rounds > 5% of total rounds → Investigate
- Retry rate > 10% → Investigate
- Timeout rate > 1% → Investigate

---

## Decision Log

**Phase 2.0 Decision**: ACCEPT AS-IS
- **Date**: 2026-03-09
- **Rationale**: Safe for production, can be enhanced in Phase 2.1
- **Risk**: LOW (duplicates are counted correctly)
- **Effort to Fix**: MEDIUM (requires cache layer)
- **Priority**: LOW (not blocking production)

---

## References

- [PHASE_2_OPERATIONAL_GUIDE.md](PHASE_2_OPERATIONAL_GUIDE.md) - Operational considerations
- [PHASE_2_PREPROD_VERIFICATION.md](PHASE_2_PREPROD_VERIFICATION.md) - Idempotency & duplicate handling
- [PHASE_2_COMPLETE_SUMMARY.md](PHASE_2_COMPLETE_SUMMARY.md) - Comprehensive reference

---

**Version**: 2.0.0  
**Status**: DOCUMENTED FOR PHASE 2.0 & PHASE 2.1 PLANNING  
**Date**: 2026-03-09
