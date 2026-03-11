# Next Concrete Backend Step: Wire /advice and /simulate

## Current State
- ✅ stats.py: Robust normalizer, 12 accumulators, error context
- ✅ advice.py: EVCalculator + AdviceEngine fully implemented
- ✅ simulator.py: HandSimulator generating HandResolvedEvent objects
- ✅ models.py: Clean Pydantic models
- ✅ rules.py: 4 presets with immutable frozen dataclass
- ⚠️ phase1_api.py: Endpoints exist but need refinement

## What's Already Working

### advice.py
- `get_advice()` function returns dict with:
  - `recommended_action`: "HIT" or "STAND"
  - `explanation`: Human-readable reason
  - `recommended_ev`: Optional float (if compute_ev=True)
  - `evs_by_action`: Optional dict of EVs for all actions
- EVCalculator with cache key canonicalization
- AdviceEngine with basic strategy lookup
- Phase 1 limitations enforced (HIT/STAND only)

### simulator.py
- `simulate_hands()` generator yields HandResolvedEvent objects
- Each event has:
  - ts, rulesId, playerKey, dealerUpcard
  - userAction, recommendedAction (both ActionEnum)
  - outcome (OutcomeEnum)
  - netUnits, betUnits
  - source="sim"
  - playerTotal, dealerTotal, playerBusted, dealerBusted
- Ready for direct ingestion into stats aggregator

### phase1_api.py
- GET /api/phase1/rules → Works ✓
- GET /api/phase1/rules/{rules_id} → Works ✓
- POST /api/phase1/sessions/{id}/advice → Calls get_advice() ✓
- POST /api/phase1/sessions/{id}/simulate → Generates hands ✓

## What Needs Refinement

### 1. /advice Endpoint
**Current:**
```python
@router.post("/sessions/{session_id}/advice", response_model=AdviceResponse)
async def get_hand_advice(session_id: str, req: AdviceRequest):
    advice = get_advice(
        rules_id=req.rules_id,
        player_cards=req.player_cards,
        dealer_upcard=req.dealer_upcard,
        can_double=False,
        can_split=False,
        can_surrender=False,
        compute_ev=req.compute_ev,
        num_trials=req.num_trials
    )
    
    if advice["recommended_action"] not in ["HIT", "STAND"]:
        advice["recommended_action"] = "STAND"
    
    return AdviceResponse(**advice)
```

**Status**: ✅ Already correct! Just needs error handling wrapper.

**Refinement needed:**
```python
@router.post("/sessions/{session_id}/advice", response_model=AdviceResponse)
async def get_hand_advice(session_id: str, req: AdviceRequest):
    try:
        advice = get_advice(
            rules_id=req.rules_id,
            player_cards=req.player_cards,
            dealer_upcard=req.dealer_upcard,
            can_double=False,
            can_split=False,
            can_surrender=False,
            compute_ev=req.compute_ev,
            num_trials=req.num_trials
        )
        
        if advice["recommended_action"] not in ["HIT", "STAND"]:
            advice["recommended_action"] = "STAND"
        
        return AdviceResponse(**advice)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Advice calculation failed: {str(e)}")
```

### 2. /simulate Endpoint
**Current:**
```python
@router.post("/sessions/{session_id}/simulate", response_model=SimulateResponse)
async def simulate_session(session_id: str, req: SimulateRequest):
    try:
        hands = []
        for hand_event in simulate_hands(req.rules_id, req.num_hands, req.casino_label):
            hands.append(hand_event.model_dump())
        
        return SimulateResponse(
            success=True,
            hands_simulated=len(hands),
            snapshot={"hands": hands}
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
```

**Issue**: Returns hands in snapshot but doesn't ingest them.

**Refinement needed:**
```python
@router.post("/sessions/{session_id}/simulate", response_model=SimulateResponse)
async def simulate_session(session_id: str, req: SimulateRequest):
    """
    Simulate hands and optionally ingest into session.
    
    Returns generated hands for bulk ingestion via /api/sessions/{id}/events
    """
    try:
        hands = []
        for hand_event in simulate_hands(req.rules_id, req.num_hands, req.casino_label):
            hands.append(hand_event)  # Keep as HandResolvedEvent objects
        
        return SimulateResponse(
            success=True,
            hands_simulated=len(hands),
            snapshot={"hands": [h.model_dump() for h in hands]}  # Serialize for response
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Simulation failed: {str(e)}")
```

**Note**: Hands are returned for bulk ingestion via Phase 0's `/api/sessions/{id}/events` endpoint.

## Integration Flow

### Advice Flow
```
Client Request
    ↓
POST /api/phase1/sessions/{id}/advice
    ↓
AdviceRequest validation (Pydantic)
    ↓
get_advice(rules_id, player_cards, dealer_upcard, compute_ev, num_trials)
    ↓
AdviceEngine.get_advice()
    ↓
Strategy lookup + optional Monte Carlo EV
    ↓
AdviceResponse (recommended_action, explanation, recommended_ev, evs_by_action)
    ↓
Client receives advice
```

### Simulation Flow
```
Client Request
    ↓
POST /api/phase1/sessions/{id}/simulate
    ↓
SimulateRequest validation (Pydantic)
    ↓
simulate_hands(rules_id, num_hands, casino_label)
    ↓
HandSimulator.generate_hands()
    ↓
For each hand:
  - Deal cards
  - Get strategy recommendation
  - Resolve hand
  - Create HandResolvedEvent
    ↓
Return SimulateResponse with hands
    ↓
Client receives hands
    ↓
Client calls POST /api/sessions/{id}/events with hands
    ↓
Phase 0 ingests via agg.ingest(event)
    ↓
Stats aggregator processes all hands
```

## Implementation Checklist

### Phase 1: Add Error Handling to /advice
- [ ] Wrap get_advice() with try/except
- [ ] Return 400 for ValueError (invalid rules_id, etc.)
- [ ] Return 500 for unexpected errors
- [ ] Test with invalid rules_id
- [ ] Test with valid request

### Phase 2: Verify /simulate Ingestion Path
- [ ] Confirm simulate_hands() returns HandResolvedEvent objects
- [ ] Verify model_dump() serialization works
- [ ] Test with num_hands=10
- [ ] Verify each hand has source="sim"
- [ ] Verify each hand has recommendedAction set

### Phase 3: Wire to Phase 0 Session Management
- [ ] Import SessionManager from sessions.py
- [ ] Get session aggregator: `agg = manager.get(session_id)`
- [ ] Ingest simulated hands: `agg.ingest(hand_event)`
- [ ] Return snapshot after ingestion

### Phase 4: Test End-to-End
- [ ] POST /api/phase1/sessions/{id}/advice → Get recommendation
- [ ] POST /api/phase1/sessions/{id}/simulate → Get hands
- [ ] POST /api/sessions/{id}/events → Ingest hands
- [ ] GET /api/sessions/{id}/snapshot → Verify stats updated

## Code Changes Required

### phase1_api.py Changes

**1. Add error handling to /advice:**
```python
@router.post("/sessions/{session_id}/advice", response_model=AdviceResponse)
async def get_hand_advice(session_id: str, req: AdviceRequest):
    try:
        advice = get_advice(
            rules_id=req.rules_id,
            player_cards=req.player_cards,
            dealer_upcard=req.dealer_upcard,
            can_double=False,
            can_split=False,
            can_surrender=False,
            compute_ev=req.compute_ev,
            num_trials=req.num_trials
        )
        
        if advice["recommended_action"] not in ["HIT", "STAND"]:
            advice["recommended_action"] = "STAND"
        
        return AdviceResponse(**advice)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Advice calculation failed: {str(e)}")
```

**2. Improve /simulate error handling:**
```python
@router.post("/sessions/{session_id}/simulate", response_model=SimulateResponse)
async def simulate_session(session_id: str, req: SimulateRequest):
    try:
        hands = []
        for hand_event in simulate_hands(req.rules_id, req.num_hands, req.casino_label):
            hands.append(hand_event)
        
        return SimulateResponse(
            success=True,
            hands_simulated=len(hands),
            snapshot={"hands": [h.model_dump() for h in hands]}
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Simulation failed: {str(e)}")
```

## Testing Examples

### Test /advice
```bash
curl -X POST http://localhost:8000/api/phase1/sessions/test-session/advice \
  -H "Content-Type: application/json" \
  -d '{
    "rules_id": "6D_H17_DAS_LS_3to2",
    "player_cards": ["10", "5"],
    "dealer_upcard": "6",
    "compute_ev": true,
    "num_trials": 10000
  }'
```

Expected response:
```json
{
  "recommended_action": "STAND",
  "explanation": "Hard 15 vs 6: STAND",
  "recommended_ev": 0.42,
  "evs_by_action": {
    "HIT": -0.15,
    "STAND": 0.42
  }
}
```

### Test /simulate
```bash
curl -X POST http://localhost:8000/api/phase1/sessions/test-session/simulate \
  -H "Content-Type: application/json" \
  -d '{
    "rules_id": "6D_H17_DAS_LS_3to2",
    "num_hands": 10,
    "casino_label": "test-casino"
  }'
```

Expected response:
```json
{
  "success": true,
  "hands_simulated": 10,
  "snapshot": {
    "hands": [
      {
        "ts": 1234567890,
        "rulesId": "6D_H17_DAS_LS_3to2",
        "playerKey": "HARD_12",
        "dealerUpcard": "6",
        "userAction": "STAND",
        "recommendedAction": "STAND",
        "outcome": "WIN",
        "netUnits": 1.0,
        "betUnits": 1.0,
        "casinoLabel": "test-casino",
        "source": "sim",
        "playerTotal": 12,
        "dealerTotal": 18,
        "playerBusted": false,
        "dealerBusted": false
      },
      ...
    ]
  }
}
```

## Next Phase (Phase 2+)

Once /advice and /simulate are wired:
1. Add DOUBLE support (with DAS/noLS variants)
2. Add SPLIT support (with resplit aces, hit split aces)
3. Add SURRENDER support (late/early)
4. Implement exact EV via recursion (vs Monte Carlo)
5. Add finite shoe tracking (vs infinite deck)

## Files to Modify
- `backend/phase1_api.py` - Add error handling to /advice and /simulate

## Files Already Complete
- `backend/advice.py` - EVCalculator + AdviceEngine ✓
- `backend/simulator.py` - HandSimulator ✓
- `backend/stats.py` - Normalizer + accumulators ✓
- `backend/models.py` - Pydantic models ✓
- `backend/rules.py` - Rule presets ✓
