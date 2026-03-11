# Phase 1 End-to-End Testing Checklist

## Prerequisites
- Backend running on `http://localhost:8000`
- Frontend running on `http://localhost:5173`
- All imports fixed (relative paths with `.` prefix)

## Core Flows (Must Pass)

### 1. Create Session (Phase 0)
**Endpoint**: `POST /api/sessions`
**Request**:
```json
{
  "type": "manual",
  "storage": "memory",
  "rolling_limit": 5000
}
```
**Expected Response**:
```json
{
  "session_id": "uuid-here",
  "type": "manual",
  "storage": "memory",
  "created_at": 1234567890.0,
  "hands": 0
}
```
**Validation**:
- [ ] Returns 200 OK
- [ ] `session_id` is a valid UUID
- [ ] `hands` is 0
- [ ] `created_at` is a timestamp

---

### 2. List Sessions
**Endpoint**: `GET /api/sessions`
**Expected Response**:
```json
[
  {
    "session_id": "uuid-here",
    "type": "manual",
    "storage": "memory",
    "created_at": 1234567890.0,
    "hands": 0
  }
]
```
**Validation**:
- [ ] Returns 200 OK
- [ ] New session appears in list
- [ ] `hands` count is accurate

---

### 3. Manual Ingest (Phase 0)
**Endpoint**: `POST /api/sessions/{session_id}/events`
**Request** (HandResolvedEvent):
```json
{
  "ts": 1234567890,
  "rulesId": "8D_H17_DAS_LS_3to2",
  "playerKey": "HARD_12",
  "dealerUpcard": "6",
  "userAction": "STAND",
  "recommendedAction": "STAND",
  "outcome": "WIN",
  "source": "manual",
  "netUnits": 1.0,
  "betUnits": 1.0
}
```
**Expected Response**:
```json
{
  "success": true,
  "snapshot": { ... }
}
```
**Validation**:
- [ ] Returns 200 OK
- [ ] `success` is true
- [ ] Snapshot is returned (not null)
- [ ] Ingest 3-5 hands with different outcomes (WIN, LOSS, PUSH)

---

### 4. Snapshot Renders (Verify Structure)
**Endpoint**: `GET /api/sessions/{session_id}/snapshot`
**Expected Response Structure**:
```json
{
  "kpis": {
    "hands": 3,
    "netUnitsTotal": 1.0,
    "netUnitsPerHand": 0.333,
    "stdDevPerHand": 0.816,
    "avgBet": 1.0
  },
  "distributions": {
    "outcomes": {
      "total": 3,
      "frequencies": [
        { "key": "WIN", "count": 2, "probability": 0.667 },
        { "key": "LOSS", "count": 1, "probability": 0.333 }
      ]
    },
    "actions": { ... },
    "sources": { ... },
    "netUnitsHistogram": [ ... ]
  },
  "tables": {
    "topSpots": [ ... ],
    "topMistakes": [ ... ],
    "bestSpotsByMean": [ ... ],
    "worstSpotsByMean": [ ... ],
    "bestRulesetsByMean": [ ... ],
    "worstRulesetsByMean": [ ... ],
    "bestCasinosByMean": [ ... ],
    "worstCasinosByMean": [ ... ]
  },
  "series": {
    "cumulativeNet": [ ... ],
    "seriesStats": { ... }
  }
}
```
**Validation**:
- [ ] Returns 200 OK
- [ ] All KPIs are numbers (not NaN)
- [ ] `hands` matches number of ingested events
- [ ] `netUnitsTotal` is sum of all net_units
- [ ] Distributions have correct structure
- [ ] Tables are arrays (may be empty initially)
- [ ] Series has cumulative net points

---

### 5. Rules List (Phase 1)
**Endpoint**: `GET /api/phase1/rules`
**Expected Response**:
```json
{
  "rules": [
    {
      "rules_id": "8D_H17_DAS_LS_3to2",
      "num_decks": 8,
      "dealer_hits_soft_17": false,
      "double_after_split": true,
      "blackjack_payout": 1.5,
      "shoe_model": "infinite",
      "surrender_type": "late",
      "double_any_two": true,
      "max_split_hands": 4,
      "resplit_aces": false,
      "hit_split_aces": false,
      "dealer_peeks_for_blackjack": true
    },
    ...
  ]
}
```
**Validation**:
- [ ] Returns 200 OK
- [ ] At least 4 presets returned
- [ ] Each preset has `rules_id` and all required fields
- [ ] Frontend dropdown normalizes `rules_id` → `rulesId` (Option A)

---

### 6. Simulate (Phase 1)
**Endpoint**: `POST /api/phase1/sessions/{session_id}/simulate`
**Request**:
```json
{
  "rules_id": "8D_H17_DAS_LS_3to2",
  "num_hands": 100,
  "casino_label": "test_casino"
}
```
**Expected Response**:
```json
{
  "success": true,
  "hands_simulated": 100,
  "snapshot": { ... }
}
```
**Validation**:
- [ ] Returns 200 OK
- [ ] `success` is true
- [ ] `hands_simulated` matches request
- [ ] Snapshot is returned with updated KPIs
- [ ] `hands` in snapshot = previous hands + 100

**Frontend Validation**:
- [ ] Snapshot updates instantly (React Query setQueryData)
- [ ] StatsCards refresh immediately
- [ ] HistogramChart updates
- [ ] ProbabilityTable updates
- [ ] TablesPanel updates
- [ ] Sessions list updates (hands count changes)

---

### 7. Delete Session
**Endpoint**: `DELETE /api/sessions/{session_id}`
**Expected Response**:
```json
{
  "success": true,
  "message": "Session deleted"
}
```
**Validation**:
- [ ] Returns 200 OK
- [ ] Session removed from list
- [ ] Frontend clears active selection
- [ ] No 404 errors on subsequent requests

---

### 8. Reset Session
**Endpoint**: `POST /api/sessions/{session_id}/reset`
**Expected Response**:
```json
{
  "success": true,
  "message": "Session reset"
}
```
**Validation**:
- [ ] Returns 200 OK
- [ ] Snapshot shows `hands: 0`
- [ ] All KPIs reset to 0
- [ ] Distributions are empty
- [ ] Tables are empty

---

## Edge Cases (High Value)

### Empty Session Snapshot
**Setup**: Create session, don't ingest anything
**Endpoint**: `GET /api/sessions/{session_id}/snapshot`
**Validation**:
- [ ] Returns 200 OK (not 404)
- [ ] `hands` is 0
- [ ] KPIs are all 0 or safe defaults
- [ ] Distributions are empty arrays
- [ ] Tables are empty arrays
- [ ] Frontend shows "No data yet" (not crash)

---

### Very Large Simulate (10k–100k hands)
**Setup**: Create session, simulate 100k hands
**Endpoint**: `POST /api/phase1/sessions/{session_id}/simulate`
**Request**:
```json
{
  "rules_id": "8D_H17_DAS_LS_3to2",
  "num_hands": 100000,
  "casino_label": "stress_test"
}
```
**Validation**:
- [ ] Backend completes within 30 seconds
- [ ] Response includes full snapshot (not truncated)
- [ ] Frontend receives snapshot without timeout
- [ ] Frontend doesn't freeze (no huge payload)
- [ ] Memory usage stays reasonable

**Performance Targets**:
- 1k hands: < 1 second
- 10k hands: < 5 seconds
- 100k hands: < 30 seconds

---

### Concurrency (Rapid Simulate Clicks)
**Setup**: Create session, click simulate button twice rapidly
**Validation**:
- [ ] Button is disabled while loading (prevents double-click)
- [ ] Only one request sent (or both complete without corruption)
- [ ] Final snapshot is consistent
- [ ] No race conditions in stats aggregation

---

### Input Validation
**Test Cases**:
1. **num_hands = 0**: Should reject or return 0 hands simulated
2. **num_hands = -100**: Should reject with 400 error
3. **num_hands = 999999**: Should clamp or reject
4. **rules_id = "invalid"**: Should return 404
5. **session_id = "invalid"**: Should return 404
6. **Empty numeric fields**: Should not send NaN

**Validation**:
- [ ] All invalid inputs return appropriate error codes
- [ ] Error messages are helpful
- [ ] Frontend shows error toast/alert

---

## Minimal Load Test

### 100k Hands into One Session
**Setup**:
1. Create session
2. Simulate 100k hands
3. Fetch snapshot
4. Repeat snapshot fetch 5 times

**Validation**:
- [ ] Initial simulate completes in < 30 seconds
- [ ] Snapshot fetch returns in < 500ms (cached)
- [ ] Memory doesn't grow unbounded
- [ ] No memory leaks after repeated fetches
- [ ] Backend stays responsive

**Memory Expectations**:
- Empty session: ~1 MB
- 100k hands (memory store): ~50-100 MB (rolling limit)
- 100k hands (tempdb): ~5-10 MB (disk-backed)

---

## Test Execution Order

1. **Start Backend**: `uvicorn main:app --reload`
2. **Start Frontend**: `npm run dev`
3. **Run Core Flows** (1-8 in order)
4. **Run Edge Cases** (in any order)
5. **Run Load Test** (last, as it's resource-intensive)

---

## Tools for Testing

### cURL (Backend API)
```bash
# Create session
curl -X POST http://localhost:8000/api/sessions \
  -H "Content-Type: application/json" \
  -d '{"type":"manual","storage":"memory","rolling_limit":5000}'

# List sessions
curl http://localhost:8000/api/sessions

# Get snapshot
curl http://localhost:8000/api/sessions/{session_id}/snapshot

# List rules
curl http://localhost:8000/api/phase1/rules

# Simulate
curl -X POST http://localhost:8000/api/phase1/sessions/{session_id}/simulate \
  -H "Content-Type: application/json" \
  -d '{"rules_id":"8D_H17_DAS_LS_3to2","num_hands":100}'
```

### Postman
- Import the cURL commands above
- Create a collection for Phase 1 API
- Use environment variables for `session_id`, `base_url`

### Frontend (Browser DevTools)
- Open Network tab
- Watch for API calls
- Verify response times
- Check for errors in Console

---

## Success Criteria

✅ **All Core Flows Pass**: 8/8 endpoints working
✅ **All Edge Cases Handled**: No crashes, proper error messages
✅ **Performance Acceptable**: 100k hands in < 30 seconds
✅ **Frontend Responsive**: No freezes, instant updates
✅ **Memory Stable**: No unbounded growth

---

## Known Issues & Workarounds

### Issue: Backend import errors
**Workaround**: Ensure all imports use relative paths (`.models`, `.rules`, etc.)

### Issue: CORS errors
**Workaround**: Frontend is on `localhost:5173`, backend allows it in `main.py`

### Issue: Snapshot takes too long
**Workaround**: Use tempdb storage for large sessions (disk-backed, not memory)

---

## Next Steps After E2E Pass

1. Deploy to staging
2. Run load test with 1000 concurrent users
3. Monitor memory/CPU
4. Add error boundaries to frontend
5. Add request logging to backend
6. Set up health checks

