# Running End-to-End Tests

## Quick Start

### 1. Terminal 1: Start Backend
```bash
cd BlackJackAss/blackjack/backend
pip install -r requirements.txt  # if not already installed
python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

Expected output:
```
INFO:     Uvicorn running on http://0.0.0.0:8000
INFO:     Application startup complete
```

### 2. Terminal 2: Start Frontend
```bash
cd BlackJackAss/blackjack/frontend
npm install  # if not already installed
npm run dev
```

Expected output:
```
  VITE v5.x.x  ready in xxx ms

  ➜  Local:   http://localhost:5173/
```

### 3. Terminal 3: Run E2E Tests
```bash
cd BlackJackAss/blackjack/backend
python test_e2e.py
```

Expected output:
```
============================================================
Phase 1 Blackjack Engine - E2E Test Suite
============================================================

✓ Backend is running
✓ Session created: uuid-here
✓ Listed 1 sessions
✓ Ingested 3 hands
✓ Snapshot retrieved: 3 hands, net=1.0
✓ Listed 4 rule presets
✓ Simulated 100 hands in 0.45s
✓ Empty snapshot handled correctly
✓ Simulated 10000 hands in 8.23s
✓ Session reset successfully
✓ Session deleted successfully

============================================================
E2E Test Suite Complete
============================================================
```

---

## Manual Testing (Browser)

### 1. Open Frontend
Navigate to `http://localhost:5173`

### 2. Test Core Flows

#### Create Session
- Click "New Session" button
- Verify new session appears in left sidebar
- Verify hands count is 0

#### Manual Ingest
- Select a session
- Fill in DataInput form:
  - Rules: Select any preset
  - Player Key: HARD_12
  - Dealer Upcard: 6
  - Action: STAND
  - Outcome: WIN
  - Bet: 1.0
  - Net: 1.0
- Click "Log Hand"
- Verify:
  - Success toast appears
  - StatsCards update (hands: 1, net: 1.0)
  - HistogramChart shows a bar
  - ProbabilityTable shows outcomes

#### Simulate
- Select a session
- Set num_hands to 100
- Click "Simulate"
- Verify:
  - Loading spinner appears
  - Snapshot updates instantly
  - StatsCards update
  - Charts refresh
  - Hands count in session list increases

#### Delete Session
- Right-click session or find delete button
- Verify session removed from list
- Verify active selection cleared

---

## Troubleshooting

### Backend Won't Start
**Error**: `ModuleNotFoundError: No module named 'models'`
**Solution**: Ensure all imports use relative paths (`.models`, `.rules`, etc.)

**Error**: `Address already in use`
**Solution**: Kill process on port 8000:
```bash
# Windows
netstat -ano | findstr :8000
taskkill /PID <PID> /F

# macOS/Linux
lsof -i :8000
kill -9 <PID>
```

### Frontend Won't Start
**Error**: `npm: command not found`
**Solution**: Install Node.js from https://nodejs.org

**Error**: `Port 5173 already in use`
**Solution**: Kill process on port 5173 or use different port:
```bash
npm run dev -- --port 5174
```

### CORS Errors
**Error**: `Access to XMLHttpRequest blocked by CORS policy`
**Solution**: Verify backend has CORS middleware:
```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

### Snapshot Takes Too Long
**Error**: Simulate 100k hands takes > 30 seconds
**Solution**: 
- Use tempdb storage instead of memory
- Reduce num_hands for testing
- Check backend CPU usage

### Frontend Freezes
**Error**: UI becomes unresponsive during large simulate
**Solution**:
- Verify React Query is caching properly
- Check browser DevTools Network tab
- Ensure snapshot payload isn't huge (should be < 1MB)

---

## Performance Benchmarks

### Expected Times (on modern hardware)

| Operation | Time | Notes |
|-----------|------|-------|
| Create session | < 10ms | Instant |
| List sessions | < 50ms | Instant |
| Manual ingest | < 100ms | Per hand |
| Get snapshot | < 100ms | Cached after first fetch |
| List rules | < 50ms | Instant |
| Simulate 100 hands | < 1s | Depends on CPU |
| Simulate 1k hands | < 5s | Depends on CPU |
| Simulate 10k hands | < 30s | Depends on CPU |
| Simulate 100k hands | < 5min | Stress test |

---

## Test Coverage

### Core Flows (8 tests)
- [x] Create session
- [x] List sessions
- [x] Manual ingest
- [x] Get snapshot
- [x] List rules
- [x] Simulate
- [x] Reset session
- [x] Delete session

### Edge Cases (2 tests)
- [x] Empty snapshot
- [x] Large simulate (10k hands)

### Total: 10 automated tests

---

## Next Steps

After E2E tests pass:

1. **Frontend Testing**
   - Test all UI components
   - Test error handling
   - Test responsive layout

2. **Load Testing**
   - Simulate 100k hands
   - Monitor memory usage
   - Check response times

3. **Deployment**
   - Build frontend: `npm run build`
   - Deploy backend to production
   - Configure reverse proxy (Nginx)
   - Set up monitoring

---

## Debugging Tips

### Check Backend Logs
```bash
# Terminal 1 (backend)
# Watch for errors in uvicorn output
```

### Check Frontend Logs
```bash
# Browser DevTools
# F12 → Console tab
# Watch for JavaScript errors
```

### Check Network Requests
```bash
# Browser DevTools
# F12 → Network tab
# Click on request to see details
```

### Check Database (if using tempdb)
```bash
# SQLite browser
# Open .kiro/sessions/*.db
# View events table
```

---

## Continuous Integration

To run tests in CI/CD pipeline:

```bash
#!/bin/bash
set -e

# Install dependencies
pip install -r backend/requirements.txt
cd frontend && npm install && cd ..

# Start backend in background
cd backend
python -m uvicorn main:app --host 0.0.0.0 --port 8000 &
BACKEND_PID=$!
sleep 2  # Wait for backend to start

# Run tests
python test_e2e.py
TEST_RESULT=$?

# Cleanup
kill $BACKEND_PID

exit $TEST_RESULT
```

