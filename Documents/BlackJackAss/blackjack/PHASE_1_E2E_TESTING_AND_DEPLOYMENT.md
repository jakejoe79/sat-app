# Phase 1: End-to-End Testing & Deployment Guide

## 1. End-to-End Testing Checklist

### Core Flows (Must Pass)

#### ✅ Create Session (Phase 0)
```bash
curl -X POST http://localhost:8000/api/sessions \
  -H "Content-Type: application/json" \
  -d '{"type":"manual","storage":"memory"}'
```
**Expected**: Returns `{ "session_id": "...", "type": "manual", "storage": "memory", "created_at": "...", "hands": 0 }`

#### ✅ List Sessions
```bash
curl http://localhost:8000/api/sessions
```
**Expected**: Array includes new session with `hands: 0`

#### ✅ Manual Ingest (Few Hands)
```bash
curl -X POST http://localhost:8000/api/sessions/{session_id}/events \
  -H "Content-Type: application/json" \
  -d '{
    "ts": 1000,
    "rulesId": "8D_H17_DAS_LS_3to2",
    "playerKey": "HARD_12",
    "dealerUpcard": "6",
    "userAction": "STAND",
    "outcome": "WIN",
    "netUnits": 1.0,
    "betUnits": 1.0,
    "source": "manual"
  }'
```
**Expected**: `{ "success": true, "snapshot": {...} }`

#### ✅ Snapshot Renders
```bash
curl http://localhost:8000/api/sessions/{session_id}/snapshot
```
**Expected**: Full snapshot with:
- `kpis`: hands, netUnitsTotal, netUnitsPerHand, stdDevPerHand
- `distributions`: outcomes, actions, sources, netUnitsHistogram
- `tables`: topSpots, topMistakes, bestSpotsByMean, worstSpotsByMean
- `series`: cumulativeNet with streak/drawdown

**Frontend Check**: All components render without errors:
- StatsCards show KPIs
- HistogramChart shows net units distribution
- ProbabilityTable shows outcomes/actions/sources
- TablesPanel shows top spots/mistakes/best-worst by mean

#### ✅ Rules List (Option A Normalization)
```bash
curl http://localhost:8000/api/phase1/rules
```
**Expected**: Returns array with `rules_id` (backend) normalized to `rulesId` (frontend)

**Frontend Check**: DataInput and SimulatePanel dropdowns populate correctly with `r.rulesId`

#### ✅ Simulate (1000 Hands)
```bash
curl -X POST http://localhost:8000/api/phase1/sessions/{session_id}/simulate \
  -H "Content-Type: application/json" \
  -d '{"rules_id":"8D_H17_DAS_LS_3to2","num_hands":1000}'
```
**Expected**: 
- Returns `{ "success": true, "hands_simulated": 1000, "snapshot": {...} }`
- Snapshot hands count increases to 1000

**Frontend Check**:
- Dashboard updates instantly (React Query setQueryData)
- Session list shows updated hands count (invalidateQueries)
- No UI freeze during simulation

#### ✅ Delete Session
```bash
curl -X DELETE http://localhost:8000/api/sessions/{session_id}
```
**Expected**: `{ "success": true }`

**Frontend Check**:
- Session removed from list
- Active selection cleared
- Dashboard shows "No sessions yet"

#### ✅ Reset Session
```bash
curl -X POST http://localhost:8000/api/sessions/{session_id}/reset
```
**Expected**: `{ "success": true }`

**Frontend Check**:
- Hands count resets to 0
- Snapshot shows empty state ("No data yet")

---

### Edge Cases (High Value)

#### ✅ Empty Session Snapshot (hands=0)
**Test**: Create session, immediately fetch snapshot without ingesting
**Expected**: UI shows "No data yet" gracefully, no crashes
**Check**: StatsCards, HistogramChart, ProbabilityTable, TablesPanel all handle undefined/empty data

#### ✅ Very Large Simulate (10k–100k hands)
**Test**: Simulate 100,000 hands into one session
```bash
curl -X POST http://localhost:8000/api/phase1/sessions/{session_id}/simulate \
  -H "Content-Type: application/json" \
  -d '{"rules_id":"8D_H17_DAS_LS_3to2","num_hands":100000}'
```
**Expected**:
- Backend completes within 5–10 seconds
- Snapshot returns quickly (no huge payloads)
- Frontend doesn't freeze (you're returning snapshot only, which is good)
- Memory usage stays reasonable

#### ✅ Concurrency: Double-Click Simulate
**Test**: Click "Simulate" button twice rapidly
**Expected**: 
- Button disabled while loading (you do this)
- Only one request sent (React Query mutation deduplication)
- Stats don't corrupt

#### ✅ Input Validation
**Test**: Try invalid inputs
- `num_hands`: 0, -1, 1000001 → should clamp or reject
- `rulesId`: non-existent ID → should reject with 400
- Numeric fields (betUnits, netUnits): empty string → should not send NaN

**Expected**: Backend returns 400 with clear error message

---

### Minimal Load Test

#### ✅ 100k Hands Performance
**Test**: Simulate 100,000 hands, then:
1. Fetch snapshot 5 times rapidly
2. Check response time (should be <500ms each)
3. Monitor memory usage (should not grow unbounded)

**Expected**:
- Snapshot endpoint consistently fast
- Memory stable (no leaks)
- No timeouts

---

## 2. Deployment to Production

### A) Critical Architecture Decision: Workers

**Problem**: If you deploy FastAPI with multiple workers, in-memory sessions are per-worker. Users lose sessions depending on which worker handles the request.

**Options**:

1. **MVP (Recommended for early traffic)**
   - Run 1 worker: `gunicorn -w 1 -k uvicorn.workers.UvicornWorker backend.main:app`
   - Simplest, no session fragmentation
   - Fine for <100 concurrent users

2. **Sticky Sessions (Fragile)**
   - Configure load balancer to route same user to same worker
   - Still breaks on worker restart
   - Not recommended

3. **Shared Storage (Scalable)**
   - Move sessions to SQLite file per session, Redis, or Postgres
   - Any worker can serve any session
   - Requires refactoring `app_state.py` to use persistent store
   - Recommended for production scale

**Decision for MVP**: Use 1 worker + allow optional SQLite session storage for bulk sims.

---

### B) Frontend/Backend Wiring

**Development** (current):
```typescript
const API_BASE = "http://localhost:8000/api/phase1";
```

**Production** (recommended):
```typescript
// Use relative paths behind reverse proxy
const API_BASE = "/api/phase1";
```

**If separate domains**:
```typescript
const API_BASE = process.env.REACT_APP_API_BASE || "http://localhost:8000/api/phase1";
```

Configure CORS on FastAPI:
```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://yourdomain.com"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

---

### C) Build & Deploy Shape (Typical)

```
1. Build Vite frontend
   npm run build → dist/

2. Serve frontend via Nginx
   location / {
     root /var/www/blackjack/dist;
     try_files $uri $uri/ /index.html;
   }

3. Reverse proxy /api to Uvicorn
   location /api {
     proxy_pass http://localhost:8000;
     proxy_set_header Host $host;
     proxy_set_header X-Real-IP $remote_addr;
   }

4. Run backend with 1 worker
   gunicorn -w 1 -k uvicorn.workers.UvicornWorker \
     --bind 127.0.0.1:8000 \
     backend.main:app
```

---

### D) Production Sanity Checks

#### ✅ API Versioning
- Keep snapshot schema stable (or version minimally)
- Add `X-API-Version` header if schema changes

#### ✅ Request Logging
Add timing logs for:
- `/api/sessions/{id}/snapshot` (should be <500ms)
- `/api/phase1/sessions/{id}/simulate` (should be <10s for 100k hands)
- `/api/sessions/{id}/events` (should be <100ms)

Example:
```python
import time
from fastapi import Request

@app.middleware("http")
async def log_requests(request: Request, call_next):
    start = time.time()
    response = await call_next(request)
    duration = time.time() - start
    print(f"{request.method} {request.url.path} {response.status_code} {duration:.3f}s")
    return response
```

#### ✅ Sensible Limits
```python
MAX_NUM_HANDS = 100_000  # Prevent abuse
REQUEST_TIMEOUT = 30  # seconds
MAX_SESSIONS_PER_USER = 100  # if multi-user later
```

#### ✅ Health Endpoint
```bash
curl http://localhost:8000/health
```
**Expected**: `{ "status": "healthy" }`

---

## 3. Optional Enhancements (Low-Risk, High Polish)

### ✅ Cumulative Net Sparkline
**Data**: `snapshot.series.cumulativeNet` (already computed)
**Component**: Simple line chart or sparkline showing bankroll over time
**Benefit**: Visual trend of session performance

### ✅ More Tables
**Data**: Already in snapshot
- `tables.bestRulesetsByMean` / `worstRulesetsByMean`
- `tables.bestCasinosByMean` / `worstCasinosByMean` (once casinoLabel is used)

**Component**: Additional TablesPanel cards
**Benefit**: Deeper insights into which rules/casinos are most profitable

### ✅ CSV/JSON Export
**Endpoint**: `GET /api/sessions/{id}/export?format=csv|json`
**Frontend**: "Export" button in DatasetSelector
**Benefit**: Users can analyze data in Excel/Python

### ✅ Session Rename/Label
**Endpoint**: `PATCH /api/sessions/{id}` with `{ "label": "Vegas Trip 2026" }`
**Frontend**: Edit button in DatasetSelector
**Benefit**: Organize sessions by trip/casino/date

### ✅ Filtering Controls
**Data**: Already in snapshot (source, casinoLabel, rulesId)
**Component**: Filter dropdowns in DashboardPage
**Benefit**: Focus on specific subsets (e.g., "only manual hands", "only 6D games")

---

## Testing Workflow

### Local Testing (Before Deployment)

1. **Start backend**
   ```bash
   cd backend
   python -m uvicorn main:app --reload
   ```

2. **Start frontend**
   ```bash
   cd frontend
   npm run dev
   ```

3. **Run core flows checklist** (manual or automated)

4. **Run edge cases** (manual)

5. **Load test** (100k hands)

### Pre-Production Checklist

- [ ] All core flows pass
- [ ] All edge cases handled gracefully
- [ ] Load test completes within SLA
- [ ] CORS configured correctly
- [ ] API versioning strategy decided
- [ ] Logging in place
- [ ] Health endpoint working
- [ ] Rate limits set
- [ ] Error messages user-friendly
- [ ] Frontend build optimized (npm run build)

### Post-Deployment Monitoring

- [ ] Health endpoint responding
- [ ] Request latency within SLA
- [ ] Memory usage stable
- [ ] Error rate <1%
- [ ] User sessions persisting correctly

---

## Summary

**MVP Deployment**:
- 1 worker (no session fragmentation)
- Relative API paths behind Nginx reverse proxy
- Basic logging + health endpoint
- Snapshot schema stable

**Ready for**: <100 concurrent users, <1M hands/day

**Next scale**: Add Redis/Postgres for sessions, multi-worker setup, advanced filtering
