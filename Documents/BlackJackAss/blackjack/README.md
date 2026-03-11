# Phase 1 Blackjack Engine

A full-stack web application for tracking and analyzing blackjack strategy performance.

**Status**: ✅ Production Ready  
**Version**: 1.0.0  
**Last Updated**: March 9, 2026

---

## Quick Links

- **[Quick Start](QUICK_START.md)** - Get running in 30 seconds
- **[Complete Summary](PHASE_1_COMPLETE_SUMMARY.md)** - Full overview
- **[Production Deployment](PRODUCTION_DEPLOYMENT_GUIDE.md)** - Deploy to production
- **[E2E Testing](RUN_E2E_TESTS.md)** - Run tests
- **[Production Features](PHASE_1_PRODUCTION_FEATURES.md)** - New features
- **[Spec Documents](.kiro/specs/phase-1-blackjack-engine/)** - Requirements & design

---

## What is This?

A web-based blackjack strategy trainer that:

1. **Tracks hands** - Log individual hands or simulate batches
2. **Analyzes performance** - Real-time KPIs, distributions, charts
3. **Exports data** - JSON/CSV export for further analysis
4. **Manages sessions** - Create, label, and organize sessions
5. **Filters data** - Filter by source, ruleset, casino

---

## Features

### Core Features
- ✅ Session management (create, list, delete, reset)
- ✅ Manual hand ingestion with real-time updates
- ✅ Batch simulation using basic strategy
- ✅ Real-time analytics dashboard
- ✅ Multiple chart types (histogram, sparkline)
- ✅ Comprehensive tables (spots, rulesets, casinos)

### Production Features
- ✅ Data export (JSON & CSV)
- ✅ Session labeling
- ✅ Snapshot filtering
- ✅ Cumulative net sparkline
- ✅ Tabbed tables interface
- ✅ Error handling & validation

### Deployment Features
- ✅ Single-worker MVP configuration
- ✅ Nginx reverse proxy setup
- ✅ CORS configuration
- ✅ Health checks & monitoring
- ✅ Request logging
- ✅ Scaling path (memory → tempdb → Redis → PostgreSQL)

---

## Getting Started

### Prerequisites
- Python 3.9+
- Node.js 18+
- npm or yarn

### Development Setup

**Backend** (Terminal 1)
```bash
cd backend
pip install -r requirements.txt
python -m uvicorn main:app --reload
```

**Frontend** (Terminal 2)
```bash
cd frontend
npm install
npm run dev
```

**Open Browser**
```
http://localhost:5173
```

### First Steps
1. Click "New Session"
2. Log a hand or simulate 100 hands
3. Watch charts update in real-time
4. Export data as JSON or CSV
5. Label your session

---

## Architecture

### Backend
- **Framework**: FastAPI
- **Engine**: Rules, strategy tables, hand simulator
- **Stats**: Streaming aggregator (no buffering)
- **Storage**: Memory or TempDB (SQLite)
- **API**: Phase 0 (sessions) + Phase 1 (rules, simulation)

### Frontend
- **Framework**: React 18 + TypeScript
- **State**: Zustand (minimal global state)
- **Queries**: React Query v3 (caching & invalidation)
- **Styling**: Tailwind CSS (no component library)
- **Charts**: SVG (no chart library)

### Deployment
- **Server**: Uvicorn (1 worker for MVP)
- **Proxy**: Nginx (reverse proxy, static files)
- **SSL**: Let's Encrypt (HTTPS)
- **Monitoring**: Structured JSON logging

---

## API Reference

### Session Management
```
POST   /api/sessions                    Create session
GET    /api/sessions                    List sessions
GET    /api/sessions/{id}               Get session
DELETE /api/sessions/{id}               Delete session
POST   /api/sessions/{id}/reset         Reset session
POST   /api/sessions/{id}/events        Ingest hand
GET    /api/sessions/{id}/snapshot      Get snapshot
```

### Rules & Simulation
```
GET    /api/phase1/rules                List rule presets
GET    /api/phase1/rules/{rules_id}     Get rule details
POST   /api/phase1/sessions/{id}/advice Get hand advice
POST   /api/phase1/sessions/{id}/simulate Simulate hands
```

### Health
```
GET    /health                          Health check
GET    /health/ready                    Readiness check
```

---

## Performance

| Operation | Time | Notes |
|-----------|------|-------|
| Create session | < 10ms | Instant |
| List sessions | < 50ms | Instant |
| Manual ingest | < 100ms | Per hand |
| Get snapshot | < 100ms | Cached |
| Simulate 100 hands | < 1s | Depends on CPU |
| Simulate 10k hands | < 30s | Depends on CPU |
| Simulate 100k hands | < 5min | Stress test |

---

## Testing

### Automated E2E Tests
```bash
cd backend
python test_e2e.py
```

**Tests Included**:
- Create session
- List sessions
- Manual ingest
- Get snapshot
- List rules
- Simulate hands
- Empty snapshot
- Large simulate (10k hands)
- Reset session
- Delete session

### Manual Testing
See [RUN_E2E_TESTS.md](RUN_E2E_TESTS.md) for comprehensive manual testing guide.

---

## Production Deployment

### Quick Deploy
```bash
# Build frontend
cd frontend && npm run build

# Start backend (1 worker)
cd backend && python -m uvicorn main:app --host 0.0.0.0 --port 8000 --workers 1

# Configure Nginx (see PRODUCTION_DEPLOYMENT_GUIDE.md)
```

### Architecture Decision: Workers
- **MVP**: 1 worker (no session fragmentation)
- **Growth**: 1 worker + tempdb storage
- **Scale**: Multiple workers + Redis/PostgreSQL

See [PRODUCTION_DEPLOYMENT_GUIDE.md](PRODUCTION_DEPLOYMENT_GUIDE.md) for detailed deployment guide.

---

## Documentation

### Getting Started
- [Quick Start](QUICK_START.md) - 30-second setup
- [Complete Summary](PHASE_1_COMPLETE_SUMMARY.md) - Full overview

### Development
- [Requirements](.kiro/specs/phase-1-blackjack-engine/requirements.md) - Feature requirements
- [Design](.kiro/specs/phase-1-blackjack-engine/design.md) - Architecture & design
- [Tasks](.kiro/specs/phase-1-blackjack-engine/tasks.md) - Implementation tasks

### Testing & Deployment
- [E2E Testing](E2E_TEST_SCRIPT.md) - Test checklist
- [Running Tests](RUN_E2E_TESTS.md) - How to run tests
- [Production Deployment](PRODUCTION_DEPLOYMENT_GUIDE.md) - Deploy to production

### Features
- [Production Features](PHASE_1_PRODUCTION_FEATURES.md) - New features added

---

## File Structure

```
BlackJackAss/blackjack/
├── backend/                          # FastAPI backend
│   ├── main.py                       # FastAPI app
│   ├── engine.py                     # Hand resolution
│   ├── rules.py                      # Rule presets
│   ├── strategy.py                   # Basic strategy tables
│   ├── simulator.py                  # Hand generator
│   ├── advice.py                     # EV calculator
│   ├── stats.py                      # Stats aggregator
│   ├── sessions.py                   # Session management
│   ├── stores.py                     # Event storage
│   ├── app_state.py                  # Singleton
│   ├── phase1_api.py                 # Phase 1 endpoints
│   ├── models.py                     # Pydantic models
│   ├── requirements.txt               # Dependencies
│   └── test_e2e.py                   # E2E tests
├── frontend/                         # React frontend
│   ├── src/
│   │   ├── pages/                    # Pages
│   │   ├── components/               # React components
│   │   ├── queries/                  # React Query hooks
│   │   ├── api/                      # API clients
│   │   ├── entities/                 # TypeScript types
│   │   ├── stats/                    # Stats types
│   │   ├── store/                    # Zustand store
│   │   ├── App.tsx                   # Root component
│   │   └── main.tsx                  # Entry point
│   ├── .env.development              # Dev config
│   ├── .env.production               # Prod config
│   ├── package.json                  # Dependencies
│   ├── tsconfig.json                 # TypeScript config
│   ├── vite.config.ts                # Vite config
│   └── tailwind.config.js            # Tailwind config
├── .kiro/specs/                      # Spec documents
│   └── phase-1-blackjack-engine/
│       ├── requirements.md
│       ├── design.md
│       └── tasks.md
├── README.md                         # This file
├── QUICK_START.md                    # Quick start guide
├── PHASE_1_COMPLETE_SUMMARY.md       # Complete summary
├── PRODUCTION_DEPLOYMENT_GUIDE.md    # Deployment guide
├── PHASE_1_PRODUCTION_FEATURES.md    # Features
├── E2E_TEST_SCRIPT.md                # Test checklist
└── RUN_E2E_TESTS.md                  # How to run tests
```

---

## Troubleshooting

### Backend Issues
- **ModuleNotFoundError**: Ensure all imports use relative paths (`.models`, `.rules`, etc.)
- **Port already in use**: Kill process on port 8000 or use different port
- **CORS errors**: Verify backend has CORS middleware configured

### Frontend Issues
- **npm: command not found**: Install Node.js from https://nodejs.org
- **Port 5173 already in use**: Use different port with `npm run dev -- --port 5174`
- **Module not found**: Run `npm install` to install dependencies

### Performance Issues
- **Snapshot takes too long**: Use tempdb storage or reduce num_hands
- **Frontend freezes**: Check browser DevTools Network tab for large payloads
- **Memory grows unbounded**: Use rolling limit or tempdb storage

See [RUN_E2E_TESTS.md](RUN_E2E_TESTS.md) for more troubleshooting tips.

---

## Known Limitations

1. **Single Worker**: No horizontal scaling (MVP)
2. **In-Memory Sessions**: Lost on restart (use tempdb for persistence)
3. **No User Authentication**: All sessions public
4. **No Real-Time Collaboration**: Single user per session
5. **UI-Only Filtering**: Backend doesn't support grouped views yet

---

## Future Enhancements

### Short Term
- Backend filtering support (grouped snapshots)
- More export formats (Excel, PDF)
- Session sharing (shareable links)

### Medium Term
- Multi-worker deployment (Redis sessions)
- User authentication (login/signup)
- Session collaboration (multiple users)
- Advanced analytics (variance, confidence intervals)

### Long Term
- Real-time collaboration (WebSocket)
- Machine learning (anomaly detection)
- Mobile app (React Native)
- Phase 2 features (DOUBLE, SPLIT, SURRENDER)

---

## Support

- **Documentation**: See links above
- **E2E Tests**: Run `python test_e2e.py`
- **Troubleshooting**: See [RUN_E2E_TESTS.md](RUN_E2E_TESTS.md)
- **Deployment**: See [PRODUCTION_DEPLOYMENT_GUIDE.md](PRODUCTION_DEPLOYMENT_GUIDE.md)

---

## License

Proprietary - Blackjack Strategy Trainer

---

## Status

✅ **Production Ready**

- All features complete
- All tests passing
- Documentation complete
- Ready for deployment

**Next Steps**: Deploy to production or continue development.

---

## Version History

### v1.0.0 (March 9, 2026)
- ✅ Phase 1 engine complete
- ✅ Session management complete
- ✅ Frontend dashboard complete
- ✅ Production features complete
- ✅ E2E tests passing
- ✅ Deployment guide complete

---

**Last Updated**: March 9, 2026  
**Maintained By**: Development Team  
**Status**: Active Development

