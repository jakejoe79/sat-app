# Phase 1 Integration Checklist: Clean Backend Architecture

## Critical Fixes Applied

### 1. ✓ Removed Duplicate Session Management
**Problem:** `phase1_api.py` had its own `session_aggregators = {}` dict, duplicating the SessionManager from Phase 0.

**Solution:** 
- Removed all session creation/management from phase1_api.py
- Phase 1 endpoints now use session_id for context only
- Actual session management delegated to existing SessionManager in sessions.py
- Endpoints reuse Phase 0 infrastructure: `/api/sessions/{id}/events`, `/api/sessions/{id}/snapshot`

**Result:**
- Single source of truth for sessions
- No data duplication
- Clean separation of concerns

### 2. ✓ Added Proper Pydantic Request/Response Models
**Problem:** `/advice` endpoint used query params (awkward for lists, hard to validate).

**Solution:**
```python
class AdviceRequest(BaseModel):
    rules_id: str
    player_cards: list[str] = Field(..., min_items=1, max_items=10)
    dealer_upcard: str
    compute_ev: bool = False
    num_trials: int = Field(default=10000, ge=100, le=200000)

class AdviceResponse(BaseModel):
    recommended_action: str
    explanation: str
    recommended_ev: Optional[float] = None
    evs_by_action: Optional[Dict[str, float]] = None

@router.post("/sessions/{session_id}/advice", response_model=AdviceResponse)
async def get_hand_advice(session_id: str, req: AdviceRequest):
    ...
```

**Benefits:**
- ✓ Type validation (min_items, max_items, ge/le bounds)
- ✓ Server-side DoS protection (num_trials capped at 200k)
- ✓ Clean JSON request body
- ✓ Automatic OpenAPI docs

### 3. ✓ Fixed Optional Field Handling
**Problem:** `event.recommendedAction.value` crashes if recommendedAction is None.

**Solution:**
```python
class HandResolvedEvent(BaseModel):
    userAction: ActionEnum
    recommendedAction: Optional[ActionEnum] = None  # Now optional
    ...
```

**In ingestion:**
```python
"recommendedAction": event.recommendedAction.value if event.recommendedAction else None
```

### 4. ✓ Added `to_dict()` to RulesPreset
**Problem:** API called `p.to_dict()` but RulesPreset didn't have it.

**Solution:**
```python
from dataclasses import asdict

@dataclass(frozen=True, slots=True)
class RulesPreset:
    ...
    
    def to_dict(self) -> dict:
        """Serialize to dict for FastAPI/Pydantic."""
        d = asdict(self)
        d["shoe_model"] = self.shoe_model.value
        d["surrender_type"] = self.surrender_type.value
        return d
```

### 5. ✓ Proper Response Models for /rules
**Problem:** Used `response_model=dict` (too vague).

**Solution:**
```python
@router.get("/rules", response_model=dict[str, list[RulesPresetOut]])
async def list_rules():
    presets = list_rule_presets()
    return {
        "rules": [RulesPresetOut.model_validate(p.to_dict()) for p in presets]
    }
```

**Benefits:**
- ✓ Explicit response type
- ✓ OpenAPI docs show exact structure
- ✓ Pydantic validation on response

### 6. ✓ Simulation Returns Hands (Not Ingested)
**Problem:** `/simulate` looped and ingested per-hand (inefficient, duplicated session logic).

**Solution:**
```python
@router.post("/sessions/{session_id}/simulate", response_model=SimulateResponse)
async def simulate_session(session_id: str, req: SimulateRequest):
    """Generate hands but do NOT ingest them."""
    hands = []
    for hand_event in simulate_hands(req.rules_id, req.num_hands, req.casino_label):
        hands.append(hand_event.model_dump())
    
    return SimulateResponse(
        success=True,
        hands_simulated=len(hands),
        snapshot={"hands": hands}  # Return for bulk ingestion
    )
```

**Workflow:**
1. POST `/api/phase1/sessions/{id}/simulate` → get list of hands
2. POST `/api/sessions/{id}/events/bulk` → ingest all at once (Phase 0 endpoint)

**Benefits:**
- ✓ Efficient bulk ingestion
- ✓ Reuses Phase 0 session management
- ✓ No duplication

## Clean Endpoint Set

### Phase 1 Specific Endpoints
```
GET  /api/phase1/rules
     → Returns: {"rules": [RulesPresetOut, ...]}

GET  /api/phase1/rules/{rules_id}
     → Returns: RulesPresetOut

POST /api/phase1/sessions/{session_id}/advice
     Body: AdviceRequest
     → Returns: AdviceResponse

POST /api/phase1/sessions/{session_id}/simulate
     Body: SimulateRequest
     → Returns: SimulateResponse (with generated hands)
```

### Reuse Phase 0 Endpoints
```
POST /api/sessions/{session_id}/events
     → Ingest single hand

POST /api/sessions/{session_id}/events/bulk
     → Ingest multiple hands (for simulate results)

GET  /api/sessions/{session_id}/snapshot
     → Get stats snapshot

GET  /api/sessions/{session_id}
     → Get session metadata

DELETE /api/sessions/{session_id}
     → Delete session
```

## Integration Steps

### 1. Add to_dict() to RulesPreset
```python
from dataclasses import asdict

def to_dict(self) -> dict:
    d = asdict(self)
    d["shoe_model"] = self.shoe_model.value
    d["surrender_type"] = self.surrender_type.value
    return d
```

### 2. Update models.py
- Add AdviceRequest, AdviceResponse
- Add SimulateRequest, SimulateResponse
- Make recommendedAction optional in HandResolvedEvent

### 3. Replace phase1_api.py
- Remove session_aggregators dict
- Use proper Pydantic models
- Delegate session management to Phase 0

### 4. Update main.py
```python
from phase1_api import router as phase1_router

app.include_router(phase1_router)
```

### 5. Test Endpoints
```bash
# List rules
curl http://localhost:8000/api/phase1/rules

# Get one rule
curl http://localhost:8000/api/phase1/rules/6D_H17_DAS_LS_3to2

# Get advice
curl -X POST http://localhost:8000/api/phase1/sessions/test-session/advice \
  -H "Content-Type: application/json" \
  -d '{
    "rules_id": "6D_H17_DAS_LS_3to2",
    "player_cards": ["10", "5"],
    "dealer_upcard": "6",
    "compute_ev": true
  }'

# Simulate hands
curl -X POST http://localhost:8000/api/phase1/sessions/test-session/simulate \
  -H "Content-Type: application/json" \
  -d '{
    "rules_id": "6D_H17_DAS_LS_3to2",
    "num_hands": 100
  }'
```

## Architecture Diagram

```
Frontend
  ↓
/api/phase1/rules              → RulesPresetOut[]
/api/phase1/rules/{id}         → RulesPresetOut
/api/phase1/sessions/{id}/advice    → AdviceResponse
/api/phase1/sessions/{id}/simulate  → SimulateResponse (hands)
  ↓
Phase 1 Router (phase1_api.py)
  ↓
Rules Engine (rules.py, strategy.py, advice.py, simulator.py)
  ↓
/api/sessions/{id}/events      → SessionManager (Phase 0)
/api/sessions/{id}/snapshot    → BlackjackStatsAggregator
  ↓
Backend Storage (MemoryEventStore or TempSqliteEventStore)
```

## Key Principles

✓ **Single source of truth** - SessionManager owns all session state  
✓ **Clean separation** - Phase 1 provides rules/advice, Phase 0 manages sessions  
✓ **Type safety** - Pydantic models validate all inputs/outputs  
✓ **Efficiency** - Bulk operations, no per-hand loops in API  
✓ **Extensibility** - Easy to add Phase 2 (splits, doubles, surrender)  
✓ **No duplication** - Reuse Phase 0 infrastructure  

## Testing Checklist

- [ ] GET /api/phase1/rules returns all 4 presets
- [ ] GET /api/phase1/rules/{rules_id} returns correct preset
- [ ] POST /api/phase1/sessions/{id}/advice validates input (min_items, max_items, num_trials bounds)
- [ ] POST /api/phase1/sessions/{id}/advice returns HIT or STAND only
- [ ] POST /api/phase1/sessions/{id}/simulate returns hands (not ingested)
- [ ] POST /api/sessions/{id}/events ingests hands correctly
- [ ] GET /api/sessions/{id}/snapshot shows stats
- [ ] recommendedAction is optional in HandResolvedEvent
- [ ] Enum values serialize correctly to JSON
- [ ] Cache keys use rules_id (stable identifier)

## Summary

✓ Removed duplicate session management  
✓ Added proper Pydantic request/response models  
✓ Fixed optional field handling  
✓ Added to_dict() serialization  
✓ Proper response models for all endpoints  
✓ Simulation returns hands for bulk ingestion  
✓ Clean separation: Phase 1 (rules/advice) + Phase 0 (sessions)  
✓ Production-ready, extensible architecture  

Ready for Phase 2+ (splits, doubles, surrender) without refactoring.
