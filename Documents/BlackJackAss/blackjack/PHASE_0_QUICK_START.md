# Phase 0 Quick Start

## Backend Setup

```bash
cd backend

# Install dependencies
pip install -r requirements.txt

# Run the server
uvicorn main:app --reload --port 8000
```

Server runs on `http://localhost:8000`

## Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Run dev server
npm run dev
```

Frontend runs on `http://localhost:5173`

## API Endpoints

### Create Session
```bash
curl -X POST http://localhost:8000/api/sessions \
  -H "Content-Type: application/json" \
  -d '{"type": "manual", "storage": "memory"}'
```

Returns:
```json
{
  "session_id": "uuid",
  "type": "manual",
  "storage": "memory",
  "created_at": 1234567890,
  "hand_count": 0
}
```

### Ingest Hand Event
```bash
curl -X POST http://localhost:8000/api/sessions/{sessionId}/events \
  -H "Content-Type: application/json" \
  -d '{
    "ts": 1234567890,
    "rulesId": "6D_H17_DAS_LS_3to2",
    "playerKey": "HARD_12",
    "dealerUpcard": "6",
    "userAction": "HIT",
    "recommendedAction": "STAND",
    "outcome": "LOSS",
    "netUnits": -1,
    "betUnits": 1,
    "source": "manual"
  }'
```

### Get Snapshot
```bash
curl http://localhost:8000/api/sessions/{sessionId}/snapshot
```

Returns complete stats snapshot with KPIs, distributions, tables, and time-series.

### List Sessions
```bash
curl http://localhost:8000/api/sessions
```

### Delete Session
```bash
curl -X DELETE http://localhost:8000/api/sessions/{sessionId}
```

## Testing

1. Create a session
2. Ingest 10+ hands
3. Get snapshot to see stats
4. Check frontend displays data

## File Structure

```
backend/
├── main.py          # FastAPI app + endpoints
├── models.py        # Pydantic models
├── stats.py         # Accumulators + aggregator
├── stores.py        # Event stores (memory + sqlite)
├── sessions.py      # Session management
└── requirements.txt
```

## Next Steps

- [ ] Build frontend components (session selector, hand input, stats display)
- [ ] Connect frontend to API
- [ ] Add filtering endpoints
- [ ] Add persistence (save/load sessions)
- [ ] Add tests
