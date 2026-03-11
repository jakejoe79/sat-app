# Quick Start Guide - Phase 1 Blackjack Engine

## 30-Second Setup

### Terminal 1: Backend
```bash
cd BlackJackAss/blackjack/backend
pip install -r requirements.txt
python -m uvicorn main:app --reload
```

### Terminal 2: Frontend
```bash
cd BlackJackAss/blackjack/frontend
npm install
npm run dev
```

### Open Browser
```
http://localhost:5173
```

**Done!** You now have a running Blackjack strategy trainer.

---

## First Steps

### 1. Create a Session
- Click "New Session" button
- Session appears in left sidebar

### 2. Log a Hand
- Select session
- Fill in DataInput form:
  - Rules: Pick any preset
  - Player Key: HARD_12
  - Dealer Upcard: 6
  - Action: STAND
  - Outcome: WIN
  - Bet: 1.0
  - Net: 1.0
- Click "Log Hand"
- Watch StatsCards update

### 3. Simulate Hands
- Set num_hands to 100
- Click "Simulate"
- Watch charts update instantly

### 4. Export Data
- Click "Export" section
- Choose JSON or CSV
- File downloads automatically

### 5. Label Session
- Click pencil icon next to session name
- Type custom label
- Click checkmark to save

---

## Common Commands

### Backend
```bash
# Start with auto-reload
python -m uvicorn main:app --reload

# Start with multiple workers (not recommended for MVP)
gunicorn main:app --workers 4 --worker-class uvicorn.workers.UvicornWorker

# Run E2E tests
python test_e2e.py

# Check health
curl http://localhost:8000/health
```

### Frontend
```bash
# Development server
npm run dev

# Build for production
npm run build

# Preview production build
npm run preview

# Lint code
npm run lint
```

---

## API Endpoints (cURL)

### Create Session
```bash
curl -X POST http://localhost:8000/api/sessions \
  -H "Content-Type: application/json" \
  -d '{"type":"manual","storage":"memory"}'
```

### List Sessions
```bash
curl http://localhost:8000/api/sessions
```

### Get Snapshot
```bash
curl http://localhost:8000/api/sessions/{session_id}/snapshot
```

### List Rules
```bash
curl http://localhost:8000/api/phase1/rules
```

### Simulate Hands
```bash
curl -X POST http://localhost:8000/api/phase1/sessions/{session_id}/simulate \
  -H "Content-Type: application/json" \
  -d '{"rules_id":"8D_H17_DAS_LS_3to2","num_hands":100}'
```

---

## File Locations

### Backend
- Main app: `backend/main.py`
- Engine: `backend/engine.py`
- Rules: `backend/rules.py`
- Strategy: `backend/strategy.py`
- Simulator: `backend/simulator.py`
- Stats: `backend/stats.py`
- Sessions: `backend/sessions.py`
- Phase 1 API: `backend/phase1_api.py`

### Frontend
- Dashboard: `frontend/src/pages/DashboardPage.tsx`
- Components: `frontend/src/components/stats/`
- Queries: `frontend/src/queries/`
- API: `frontend/src/api/`
- Types: `frontend/src/entities/` and `frontend/src/stats/`

### Documentation
- Requirements: `.kiro/specs/phase-1-blackjack-engine/requirements.md`
- Design: `.kiro/specs/phase-1-blackjack-engine/design.md`
- Tasks: `.kiro/specs/phase-1-blackjack-engine/tasks.md`
- E2E Tests: `E2E_TEST_SCRIPT.md`
- Deployment: `PRODUCTION_DEPLOYMENT_GUIDE.md`
- Features: `PHASE_1_PRODUCTION_FEATURES.md`
- Summary: `PHASE_1_COMPLETE_SUMMARY.md`

---

## Troubleshooting

### Backend won't start
```bash
# Check if port 8000 is in use
netstat -ano | findstr :8000

# Kill process
taskkill /PID <PID> /F

# Try different port
python -m uvicorn main:app --port 8001
```

### Frontend won't start
```bash
# Clear node_modules and reinstall
rm -rf node_modules package-lock.json
npm install

# Try different port
npm run dev -- --port 5174
```

### CORS errors
- Verify backend has CORS middleware
- Check frontend API_BASE matches backend URL
- See PRODUCTION_DEPLOYMENT_GUIDE.md

### Snapshot takes too long
- Use tempdb storage instead of memory
- Reduce num_hands for testing
- Check CPU usage

---

## Performance Tips

### For Development
- Use 1 worker (default)
- Use memory storage (fast)
- Keep num_hands < 1000 for testing

### For Production
- Use 1 worker (MVP) or multiple with Redis
- Use tempdb for large simulations
- Set max_hands limit (e.g., 100k)
- Configure request timeouts

---

## Next Steps

1. **Run E2E Tests**
   ```bash
   cd backend
   python test_e2e.py
   ```

2. **Read Documentation**
   - Start with `PHASE_1_COMPLETE_SUMMARY.md`
   - Then read `PRODUCTION_DEPLOYMENT_GUIDE.md`

3. **Deploy to Production**
   - Follow `PRODUCTION_DEPLOYMENT_GUIDE.md`
   - Use Nginx reverse proxy
   - Configure SSL/TLS

4. **Monitor & Scale**
   - Watch memory usage
   - Monitor request times
   - Scale to multiple workers if needed

---

## Key Features

✅ **Session Management**
- Create, list, delete, reset sessions
- Label sessions with custom names

✅ **Manual Ingestion**
- Log individual hands
- Real-time snapshot updates

✅ **Batch Simulation**
- Simulate N hands using basic strategy
- Instant snapshot updates

✅ **Real-Time Analytics**
- KPIs (hands, net, std dev, avg bet)
- Distributions (outcomes, actions, sources)
- Charts (histogram, sparkline)
- Tables (spots, rulesets, casinos)

✅ **Data Export**
- JSON export (complete data)
- CSV export (human-readable)

✅ **Filtering**
- Filter by source (manual/sim)
- Filter by ruleset
- Filter by casino

---

## Architecture

```
Frontend (React)
    ↓
API Layer (normalization)
    ↓
Backend (FastAPI)
    ↓
Engine (rules, strategy, simulation)
    ↓
Stats Aggregator (streaming)
    ↓
Session Store (memory/tempdb)
```

---

## Support

- **Documentation**: See `.kiro/specs/phase-1-blackjack-engine/`
- **E2E Tests**: Run `python test_e2e.py`
- **Troubleshooting**: See `RUN_E2E_TESTS.md`
- **Deployment**: See `PRODUCTION_DEPLOYMENT_GUIDE.md`

---

## Status

✅ **Production Ready**

All features complete, tested, and documented.

Ready for deployment and scaling.

