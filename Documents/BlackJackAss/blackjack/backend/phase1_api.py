"""Phase 1 API Integration: Rules, Advice, and Simulation endpoints"""
from fastapi import APIRouter, HTTPException
from typing import Optional, List
from uuid import uuid4
import time
try:
    from .models import (
        RulesPresetOut, AdviceRequest, AdviceResponse,
        SimulateRequest, SimulateResponse,
        SplitRoundRequest, SplitRoundResponse
    )
    from .rules import list_rule_presets, get_rules
    from .advice import get_advice
    from .simulator import simulate_hands
    from .app_state import session_manager
except ImportError:
    from models import (
        RulesPresetOut, AdviceRequest, AdviceResponse,
        SimulateRequest, SimulateResponse,
        SplitRoundRequest, SplitRoundResponse
    )
    from rules import list_rule_presets, get_rules
    from advice import get_advice
    from simulator import simulate_hands
    from app_state import session_manager


router = APIRouter(prefix="/api/phase1", tags=["phase1"])


# ============================================================================
# HELPER: Get session or raise 404
# ============================================================================

def get_stats_session(session_id: str):
    """
    Get a session from the manager.
    
    Raises:
        404: If session not found
    """
    session = session_manager.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail=f"Session not found: {session_id}")
    return session


# ============================================================================
# RULES ENDPOINTS
# ============================================================================

@router.get("/rules", response_model=dict[str, list[RulesPresetOut]])
async def list_rules():
    """
    List all available rule presets.
    
    Returns:
        {
            "rules": [RulesPresetOut, ...]
        }
    """
    presets = list_rule_presets()
    return {
        "rules": [RulesPresetOut.model_validate(p.to_dict()) for p in presets]
    }


@router.get("/rules/{rules_id}", response_model=RulesPresetOut)
async def get_rule_details(rules_id: str):
    """
    Get details for a specific rule preset.
    
    Returns:
        Full RulesPresetOut with all fields
    """
    try:
        rules = get_rules(rules_id)
        return RulesPresetOut.model_validate(rules.to_dict())
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


# ============================================================================
# ADVICE ENDPOINT (Phase 1: HIT/STAND only)
# ============================================================================

@router.post("/sessions/{session_id}/advice", response_model=AdviceResponse)
async def get_hand_advice(session_id: str, req: AdviceRequest):
    """
    Get strategy recommendation and optional EV for a hand.
    
    Phase 1 limitations:
    - Only HIT and STAND actions supported
    - Splits, doubles, and surrender not yet implemented
    
    Args:
        session_id: Session ID (validates session exists)
        req: AdviceRequest with rules_id, player_cards, dealer_upcard, etc.
    
    Returns:
        AdviceResponse with recommended_action, explanation, and optional EV
    
    Raises:
        400: Invalid rules_id or missing required fields
        404: Session not found
        500: Unexpected error during advice calculation
    """
    try:
        # Validate session exists
        _ = get_stats_session(session_id)
        
        # Phase 1: Only HIT and STAND are supported
        advice = get_advice(
            rules_id=req.rules_id,
            player_cards=req.player_cards,
            dealer_upcard=req.dealer_upcard,
            can_double=False,  # Phase 2+
            can_split=False,   # Phase 2+
            can_surrender=False,  # Phase 2+
            compute_ev=req.compute_ev,
            num_trials=req.num_trials
        )
        
        # Ensure only HIT/STAND are returned
        if advice["recommended_action"] not in ["HIT", "STAND"]:
            advice["recommended_action"] = "STAND"  # Conservative fallback
        
        return AdviceResponse(**advice)
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Advice calculation failed: {str(e)}")


# ============================================================================
# SIMULATION ENDPOINT
# ============================================================================

@router.post("/sessions/{session_id}/simulate", response_model=SimulateResponse)
async def simulate_session(session_id: str, req: SimulateRequest):
    """
    Simulate hands using basic strategy policy and ingest into session.
    
    Batches ingestion for performance (single transaction for SQLite).
    
    Args:
        session_id: Session ID (must exist)
        req: SimulateRequest with rules_id, num_hands, casino_label
    
    Returns:
        SimulateResponse with success status, hand count, and updated snapshot
    
    Raises:
        400: Invalid rules_id or invalid parameters
        404: Session not found
        500: Unexpected error during simulation
    """
    import time
    
    try:
        # Get session (validates it exists)
        session = get_stats_session(session_id)
        
        # Generate all hands first (timing: generation)
        t_gen_start = time.time()
        hands = []
        for ev in simulate_hands(req.rules_id, req.num_hands, req.casino_label):
            hands.append(ev)
        t_gen_elapsed = time.time() - t_gen_start
        
        # Batch ingest all hands (timing: ingestion)
        t_ingest_start = time.time()
        await session.ingest_bulk(hands)
        t_ingest_elapsed = time.time() - t_ingest_start
        
        return SimulateResponse(
            success=True,
            hands_simulated=len(hands),
            snapshot=session.snapshot()  # Return updated snapshot
        )
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Simulation failed: {str(e)}")


# ============================================================================
# SPLIT ROUND ENDPOINT (Phase 2)
# ============================================================================

@router.post("/sessions/{session_id}/events/split_round", response_model=SplitRoundResponse)
async def ingest_split_round(session_id: str, req: SplitRoundRequest):
    """
    Ingest a split round (multiple hands from a single split decision).
    
    Phase 2 feature: Tracks split decisions and their outcomes.
    
    Args:
        session_id: Session ID (must exist)
        req: SplitRoundRequest with originPlayerKey, hands[], etc.
    
    Returns:
        SplitRoundResponse with roundId, handsIngested, and timestamp
    
    Raises:
        400: Invalid request (e.g., < 2 hands)
        404: Session not found
        500: Unexpected error during ingestion
    """
    try:
        # Get session (validates it exists)
        session = get_stats_session(session_id)
        
        # Generate round and hand IDs
        round_id = str(uuid4())
        ts = req.ts or int(time.time() * 1000)  # milliseconds
        total_hands = len(req.hands)
        
        # Build normalized events for bulk ingest
        events = []
        for i, hand in enumerate(req.hands):
            event = {
                "ts": ts,
                "rulesId": req.rulesId,
                "dealerUpcard": req.dealerUpcard,
                "playerKey": hand.playerKey,
                "userAction": hand.userAction.value if hasattr(hand.userAction, "value") else hand.userAction,
                "outcome": hand.outcome.value if hasattr(hand.outcome, "value") else hand.outcome,
                "netUnits": hand.netUnits,
                "betUnits": hand.betUnits,
                "source": req.source.value if hasattr(req.source, "value") else req.source,
                "casinoLabel": req.casinoLabel,
                # Phase 2 fields
                "roundId": round_id,
                "handId": str(uuid4()),
                "splitIndex": i,
                "totalSplitHands": total_hands,
                "originPlayerKey": req.originPlayerKey if i == 0 else None,
                "originDecision": "SPLIT" if i == 0 else None,
            }
            events.append(event)
        
        # Bulk ingest (Task 1.7: uses append_many for single transaction)
        await session.ingest_bulk(events)
        
        return SplitRoundResponse(
            success=True,
            roundId=round_id,
            handsIngested=total_hands,
            ts=ts,
        )
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Split round ingestion failed: {str(e)}")


# ============================================================================
# NOTES FOR INTEGRATION
# ============================================================================
# 
# This router provides Phase 1-specific endpoints:
# - GET  /api/phase1/rules              → List all rule presets
# - GET  /api/phase1/rules/{rules_id}   → Get one preset
# - POST /api/phase1/sessions/{id}/advice    → Get recommendation + EV
# - POST /api/phase1/sessions/{id}/simulate  → Generate and ingest hands
#
# Session Management:
# - Uses Phase 0's SessionManager (single source of truth)
# - Imported from app_state.py to avoid circular imports
# - All sessions created via Phase 0 endpoints
# - Phase 1 /simulate ingests directly into session store + aggregator
#
# Reuse existing Phase 0 endpoints for:
# - POST /api/sessions/{id}/events      → Manual hand ingestion
# - GET  /api/sessions/{id}/snapshot    → Get stats snapshot
# - GET  /api/sessions/{id}             → Get session metadata
# - DELETE /api/sessions/{id}           → Delete session
#
# The session_id parameter validates that the session exists.
# Actual session management (storage, aggregation) is handled by the
# SessionManager in sessions.py (single global instance in app_state.py).
#
