# Phase 0: Local Development Implementation Guide

## Overview
Build the core stats engine + API in FastAPI, display in React frontend. No migrations, no hosting—just local development.

## Stack
- **Frontend**: React 18 + Vite + TypeScript (already set up)
- **Backend**: FastAPI + Python (already set up)
- **Storage**: SQLite file DB (`./data/dev.sqlite`)
- **ORM**: SQLModel (already in requirements.txt)
- **In-memory**: Rolling session for real-time updates

## Why This Stack
- FastAPI: excellent for streaming endpoints, background tasks, clean Pydantic schemas
- SQLModel: bridges FastAPI + SQLAlchemy, easy SQLite → Postgres migration later
- Separation: frontend/backend can scale independently
- One command dev: `docker-compose up` or Makefile later

## Phase 0 Deliverables

### Backend (`backend/main.py`)

#### 1. Core Classes (Copy from BACKEND_SPEC.md)
```python
# stats.py
class StreamingAccumulator: ...
class FrequencyCounter: ...
class GroupedStreamingStats: ...
class Histogram: ...
class TimeSeries: ...
class BlackjackStatsAggregator: ...
```

#### 2. Event Stores
```python
# stores.py
class EventStore: ...
class MemoryEventStore: ...
class TempSqliteEventStore: ...
```

#### 3. Session Management
```python
# sessions.py
class StatsSession: ...
class SessionManager: ...
```

#### 4. Pydantic Models
```python
# models.py
class HandResolvedEvent(BaseModel):
    ts: int
    rulesId: str
    playerKey: str
    dealerUpcard: str
    userAction: str
    recommendedAction: str
    outcome: str
    netUnits: float
    betUnits: float
    casinoLabel: Optional[str] = None
    source: Optional[str] = "manual"

class SessionCreate(BaseModel):
    type: str  # "manual" | "sim"
    storage: str  # "memory" | "tempdb"
    rolling_limit: int = 5000

class SnapshotResponse(BaseModel):
    kpis: dict
    distributions: dict
    tables: dict
    series: dict
```

#### 5. API Endpoints
```python
# main.py
@app.post("/api/sessions")
async def create_session(req: SessionCreate):
    # Create session, return sessionId

@app.post("/api/sessions/{sessionId}/events")
async def ingest_hand(sessionId: str, event: HandResolvedEvent):
    # Ingest hand, return updated snapshot

@app.get("/api/sessions/{sessionId}/snapshot")
async def get_snapshot(sessionId: str):
    # Return current snapshot

@app.delete("/api/sessions/{sessionId}")
async def delete_session(sessionId: str):
    # Cleanup + remove

@app.get("/api/sessions")
async def list_sessions():
    # Return all active sessions
```

### Frontend (`frontend/src/`)

#### 1. API Client
```typescript
// api/client.ts
export const api = {
  createSession: (type: string, storage: string) => 
    fetch('/api/sessions', { method: 'POST', body: JSON.stringify({type, storage}) }),
  
  ingestHand: (sessionId: string, event: HandResolvedEvent) =>
    fetch(`/api/sessions/${sessionId}/events`, { method: 'POST', body: JSON.stringify(event) }),
  
  getSnapshot: (sessionId: string) =>
    fetch(`/api/sessions/${sessionId}/snapshot`),
  
  deleteSession: (sessionId: string) =>
    fetch(`/api/sessions/${sessionId}`, { method: 'DELETE' }),
  
  listSessions: () =>
    fetch('/api/sessions')
}
```

#### 2. Components
```typescript
// components/SessionSelector.tsx
// Dropdown to select or create session

// components/HandInput.tsx
// Form to input hand event (playerKey, dealerUpcard, userAction, outcome, netUnits, etc.)

// components/StatsDisplay.tsx
// Display KPIs, top spots, mistakes, bankroll graph

// components/BankrollGraph.tsx
// Chart of cumulative net units over time
```

#### 3. State Management (Zustand)
```typescript
// store/sessionStore.ts
export const useSessionStore = create((set) => ({
  sessionId: null,
  snapshot: null,
  setSession: (id) => set({ sessionId: id }),
  setSnapshot: (snap) => set({ snapshot: snap }),
}))
```

## Dev Setup

### Terminal 1: Backend
```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

### Terminal 2: Frontend
```bash
cd frontend
npm install
npm run dev
# Runs on http://localhost:5173
```

### CORS Setup
In `backend/main.py`:
```python
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

## Success Criteria

- [ ] Create session (memory or sqlite)
- [ ] Ingest 10+ hands via POST /api/sessions/{id}/events
- [ ] Get snapshot with:
  - KPIs (hands, netUnitsTotal, netUnitsPerHand, stdDev, avgBet)
  - Distributions (outcomes, actions, netUnitsHistogram)
  - Tables (topSpots, topMistakes, worstSpots, bestSpots)
  - Series (cumulativeNet graph, drawdown, streak)
- [ ] Frontend displays stats in real-time
- [ ] No external dependencies (runs locally)

## File Structure

```
blackjack/
├── backend/
│   ├── main.py              # FastAPI app + endpoints
│   ├── stats.py             # Accumulators + aggregator
│   ├── stores.py            # Event stores
│   ├── sessions.py          # Session management
│   ├── models.py            # Pydantic models
│   ├── requirements.txt      # Dependencies
│   └── data/
│       └── dev.sqlite       # SQLite DB (created on first run)
├── frontend/
│   ├── src/
│   │   ├── App.tsx
│   │   ├── api/
│   │   │   └── client.ts
│   │   ├── components/
│   │   │   ├── SessionSelector.tsx
│   │   │   ├── HandInput.tsx
│   │   │   ├── StatsDisplay.tsx
│   │   │   └── BankrollGraph.tsx
│   │   ├── store/
│   │   │   └── sessionStore.ts
│   │   └── index.css
│   ├── package.json
│   └── vite.config.ts
└── docker-compose.yml       # (Phase 1: one-command dev)
```

## Next Steps (Phase 1)

- [ ] Add filtering endpoints (by ruleset, casino, source)
- [ ] Persist sessions to SQLite
- [ ] Add error handling + validation
- [ ] Add tests for accumulators
- [ ] Create Makefile or docker-compose for one-command dev

## Notes

- Keep stats in memory (fast), store events in DB (persistence)
- Rolling buffer (5000 events) for real-time sessions
- Temp SQLite for simulator runs (survives process crash)
- No authentication yet (Phase 5)
- No background workers yet (Phase 3+)
