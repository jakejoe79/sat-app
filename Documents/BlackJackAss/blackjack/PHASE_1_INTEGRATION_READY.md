# Phase 1 Integration Ready - Quick Start

## Status: ✅ All Components Ready for Integration

The Phase 1 Blackjack Engine is complete and ready to integrate with Phase 0 session management.

## What's Ready

### Core Components
- ✅ **rules.py**: 4 rule presets with immutable frozen dataclass
- ✅ **models.py**: Clean Pydantic models (duplicates removed)
- ✅ **stats.py**: Robust normalizer supporting all input formats
- ✅ **advice.py**: EV calculator with cache optimization
- ✅ **simulator.py**: Hand generation with basic strategy
- ✅ **phase1_api.py**: FastAPI router with clean endpoints

### Key Features
- ✅ Monte Carlo EV calculation (10k-50k trials, configurable)
- ✅ Basic strategy tables (hard/soft/pair lookup)
- ✅ 4 online-casino realistic rule presets
- ✅ Robust event normalization (Pydantic, camelCase/snake_case, enums)
- ✅ Phase 1 limitations enforced (HIT/STAND only)
- ✅ Cache key canonicalization for better hit rate

## Integration Steps

### Step 1: Import Phase 1 Router in main.py

```python
# In main.py, after other imports
from phase1_api import router as phase1_router

# After creating FastAPI app
app = FastAPI()

# Include Phase 1 router
app.include_router(phase1_router)

# Include other routers (Phase 0, etc.)
app.include_router(sessions_router)
app.include_router(events_router)
```

### Step 2: Verify SessionManager Integration

The Phase 1 endpoints use `session_id` for context/logging only. Actual session management is handled by Phase 0's SessionManager.

**In phase1_api.py endpoints:**
- `session_id` parameter is passed but not used for session lookup
- All session operations go through Phase 0's `/api/sessions/{id}/events` endpoint
- No duplicate session system needed

### Step 3: Test the Integration

```bash
# List all rule presets
curl http://localhost:8000/api/phase1/rules

# Get one preset
curl http://localhost:8000/api/phase1/rules/6D_H17_DAS_LS_3to2

# Get advice for a hand
curl -X POST http://localhost:8000/api/phase1/sessions/session-123/advice \
  -H "Content-Type: application/json" \
  -d '{
    "rules_id": "6D_H17_DAS_LS_3to2",
    "player_cards": ["10", "5"],
    "dealer_upcard": "6",
    "compute_ev": true,
    "num_trials": 10000
  }'

# Simulate hands
curl -X POST http://localhost:8000/api/phase1/sessions/session-123/simulate \
  -H "Content-Type: application/json" \
  -d '{
    "rules_id": "6D_H17_DAS_LS_3to2",
    "num_hands": 100,
    "casino_label": "online-casino-1"
  }'
```

## API Endpoints

### Rules Endpoints
```
GET  /api/phase1/rules
     Returns: { "rules": [RulesPresetOut, ...] }

GET  /api/phase1/rules/{rules_id}
     Returns: RulesPresetOut
```

### Advice Endpoint
```
POST /api/phase1/sessions/{session_id}/advice
     Request:  AdviceRequest
     Response: AdviceResponse
     
     AdviceRequest:
     {
       "rules_id": str,
       "player_cards": list[str],
       "dealer_upcard": str,
       "compute_ev": bool (default: false),
       "num_trials": int (default: 10000, max: 200000)
     }
     
     AdviceResponse:
     {
       "recommended_action": str,
       "explanation": str,
       "recommended_ev": float (optional),
       "evs_by_action": dict (optional)
     }
```

### Simulation Endpoint
```
POST /api/phase1/sessions/{session_id}/simulate
     Request:  SimulateRequest
     Response: SimulateResponse
     
     SimulateRequest:
     {
       "rules_id": str,
       "num_hands": int (default: 100, max: 100000),
       "casino_label": str (optional)
     }
     
     SimulateResponse:
     {
       "success": bool,
       "hands_simulated": int,
       "snapshot": dict (contains generated hands)
     }
```

## Event Ingestion Flow

### Option A: Direct Ingestion (Recommended)
```python
# In your ingest endpoint
from stats import BlackjackStatsAggregator

agg = BlackjackStatsAggregator()

# Accept HandResolvedEvent Pydantic model
event = HandResolvedEvent(...)
agg.ingest(event)  # Normalizer handles it automatically
```

### Option B: Dict Ingestion (Backward Compatible)
```python
# Normalizer supports both camelCase and snake_case
event_dict = {
    "ts": 1234567890,
    "rulesId": "6D_H17_DAS_LS_3to2",  # camelCase
    "playerKey": "HARD_12",
    "dealerUpcard": "6",
    "userAction": "HIT",
    "outcome": "WIN",
    "netUnits": 1.0,
    "betUnits": 1.0
}
agg.ingest(event_dict)  # Works!
```

## Error Handling

### Validation Errors (400)
```python
# In ingest endpoint
try:
    agg.ingest(event)
except KeyError as e:
    raise HTTPException(status_code=400, detail=str(e))
except Exception as e:
    raise HTTPException(status_code=400, detail=str(e))
```

### Not Found Errors (404)
```python
# In /rules/{rules_id} endpoint
try:
    rules = get_rules(rules_id)
except ValueError as e:
    raise HTTPException(status_code=404, detail=str(e))
```

## Rule Presets Available

### 1. 8D_H17_DAS_LS_3to2
- 8 decks, dealer hits soft 17
- Double after split: Yes
- Late surrender: Yes
- Blackjack payout: 3:2 (1.5x)

### 2. 6D_H17_DAS_noLS_3to2
- 6 decks, dealer hits soft 17
- Double after split: Yes
- Late surrender: No
- Blackjack payout: 3:2 (1.5x)

### 3. 6D_S17_DAS_LS_3to2
- 6 decks, dealer stands on soft 17
- Double after split: Yes
- Late surrender: Yes
- Blackjack payout: 3:2 (1.5x)

### 4. 6D_H17_DAS_noLS_6to5
- 6 decks, dealer hits soft 17
- Double after split: Yes
- Late surrender: No
- Blackjack payout: 6:5 (1.2x) - worse for player

## Phase 1 Limitations

- ✅ HIT and STAND only
- ❌ DOUBLE not supported (Phase 2+)
- ❌ SPLIT not supported (Phase 2+)
- ❌ SURRENDER not supported (Phase 2+)

The advice endpoint will return only HIT or STAND, with conservative fallback to STAND if unsupported actions are encountered.

## Next Steps

1. Import phase1_api router in main.py
2. Run integration tests (see Test the Integration section above)
3. Verify event ingestion works with normalizer
4. Deploy Phase 1 to production
5. Plan Phase 2 (DOUBLE, SPLIT, SURRENDER support)

## Questions?

Refer to:
- `PHASE_1_SKELETON.md` - Architecture overview
- `PHASE_1_NORMALIZER_PATTERN.md` - Event normalization details
- `PHASE_1_INTEGRATION_CHECKLIST.md` - Clean architecture reference
