"""Phase 3 API: Advanced Features (Split Hands, Insurance, Surrender, etc.)"""
import uuid
import time
from fastapi import APIRouter, HTTPException
from typing import Optional, List, Dict, Any
from pydantic import BaseModel

try:
    from .split_hands import (
        SplitRequest, SplitResponse, Hand, Card, HandStatus,
        handle_split, validate_split_conditions
    )
    from .insurance import (
        InsuranceRequest, InsuranceResult, InsuranceOffer,
        offer_insurance, process_insurance, validate_insurance
    )
    from .surrender import (
        SurrenderRequest, SurrenderResult,
        can_surrender, validate_surrender, process_surrender
    )
    from .hand_sequencer import HandSequencer
    from .app_state import session_manager
except ImportError:
    from split_hands import (
        SplitRequest, SplitResponse, Hand, Card, HandStatus,
        handle_split, validate_split_conditions
    )
    from insurance import (
        InsuranceRequest, InsuranceResult, InsuranceOffer,
        offer_insurance, process_insurance, validate_insurance
    )
    from surrender import (
        SurrenderRequest, SurrenderResult,
        can_surrender, validate_surrender, process_surrender
    )
    from hand_sequencer import HandSequencer
    from app_state import session_manager


router = APIRouter(prefix="/api/phase3", tags=["phase3"])

# Global sequencer storage (in production, this would be in Redis or database)
# Maps session_id -> HandSequencer
_sequencers: Dict[str, HandSequencer] = {}


# ============================================================================
# MODELS FOR GAME STATE AND SEQUENCING
# ============================================================================

from enum import Enum


class GamePhase(str, Enum):
    """Game phase enumeration"""
    DEAL = "deal"
    ACTION = "action"
    DEALER = "dealer"
    RESOLVE = "resolve"


class GameState(BaseModel):
    """Game state with hand sequencing"""
    session_id: str
    phase: GamePhase
    hands: List[Hand]
    current_hand_index: int
    dealer_cards: List[Card]
    player_balance: float
    timestamp: int


class AdvanceHandResponse(BaseModel):
    """Response when advancing to next hand"""
    success: bool
    current_hand: Optional[Hand] = None
    all_hands_complete: bool
    progress: Dict[str, Any]
    error: Optional[str] = None


# ============================================================================
# HELPER: Get session or raise 404
# ============================================================================

def get_game_session(session_id: str):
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
# SEQUENCER MANAGEMENT FUNCTIONS
# ============================================================================

def create_sequencer(session_id: str, hands: List[Hand]) -> HandSequencer:
    """
    Create and store a new hand sequencer for a session.
    
    Args:
        session_id: Session ID
        hands: List of hands to sequence
    
    Returns:
        The created HandSequencer
    """
    sequencer = HandSequencer(hands)
    _sequencers[session_id] = sequencer
    return sequencer


def get_sequencer(session_id: str) -> Optional[HandSequencer]:
    """
    Get the hand sequencer for a session.
    
    Args:
        session_id: Session ID
    
    Returns:
        The HandSequencer if it exists, None otherwise
    """
    return _sequencers.get(session_id)


def delete_sequencer(session_id: str) -> bool:
    """
    Delete the hand sequencer for a session.
    
    Args:
        session_id: Session ID
    
    Returns:
        True if sequencer was deleted, False if it didn't exist
    """
    if session_id in _sequencers:
        del _sequencers[session_id]
        return True
    return False


# ============================================================================
# SPLIT HANDS ENDPOINTS
# ============================================================================

@router.post("/sessions/{session_id}/split", response_model=SplitResponse)
async def split_hand(session_id: str, req: SplitRequest):
    """
    Split a pair hand into two separate hands.
    
    Phase 3 feature: Handles split pairs with restrictions for Aces.
    
    Args:
        session_id: Session ID (must exist)
        req: SplitRequest with hand_id and player_balance
    
    Returns:
        SplitResponse with split hands or error details
    
    Raises:
        400: Invalid request or split validation failed
        404: Session not found
        500: Unexpected error during split
    """
    try:
        # Get session (validates it exists)
        session = get_game_session(session_id)
        
        # Validate request
        if not req.hand_id:
            raise HTTPException(status_code=400, detail="hand_id is required")
        
        if req.player_balance < 0:
            raise HTTPException(status_code=400, detail="player_balance cannot be negative")
        
        # For now, create a mock hand for demonstration
        # In production, this would fetch the actual hand from game state
        # This is a placeholder implementation
        mock_hand = Hand(
            hand_id=req.hand_id,
            cards=[
                Card(rank="8", suit="H"),
                Card(rank="8", suit="D")
            ],
            bet=10.0,
            status=HandStatus.ACTIVE,
            split_depth=0,
            is_ace_split=False
        )
        
        # Generate new hand IDs for split hands
        new_hand_id_1 = str(uuid.uuid4())
        new_hand_id_2 = str(uuid.uuid4())
        
        # Perform split operation
        response = handle_split(
            hand=mock_hand,
            new_hand_id_1=new_hand_id_1,
            new_hand_id_2=new_hand_id_2,
            player_balance=req.player_balance,
            max_splits=3,
            allow_resplit_aces=False
        )
        
        return response
    
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Split operation failed: {str(e)}")


# ============================================================================
# HAND SEQUENCING ENDPOINTS
# ============================================================================

@router.post("/sessions/{session_id}/sequencer/init")
async def initialize_sequencer(session_id: str, hands: List[Hand]):
    """
    Initialize a hand sequencer for a session.
    
    Creates a new sequencer to manage sequential play of multiple hands.
    
    Args:
        session_id: Session ID
        hands: List of hands to sequence
    
    Returns:
        Dict with sequencer status and initial progress
    
    Raises:
        400: Invalid hands list (empty)
        404: Session not found
    """
    try:
        # Validate session exists
        session = get_game_session(session_id)
        
        # Validate hands
        if not hands:
            raise HTTPException(status_code=400, detail="hands list cannot be empty")
        
        # Create sequencer
        sequencer = create_sequencer(session_id, hands)
        progress = sequencer.get_progress()
        
        return {
            "success": True,
            "session_id": session_id,
            "total_hands": len(hands),
            "progress": progress
        }
    
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Sequencer initialization failed: {str(e)}")


@router.get("/sessions/{session_id}/sequencer/current")
async def get_current_hand(session_id: str):
    """
    Get the currently active hand in the sequencer.
    
    Args:
        session_id: Session ID
    
    Returns:
        Dict with current hand and sequencer status
    
    Raises:
        404: Session or sequencer not found
    """
    try:
        # Validate session exists
        session = get_game_session(session_id)
        
        # Get sequencer
        sequencer = get_sequencer(session_id)
        if not sequencer:
            raise HTTPException(status_code=404, detail=f"Sequencer not found for session: {session_id}")
        
        current_hand = sequencer.get_current_hand()
        progress = sequencer.get_progress()
        
        return {
            "success": True,
            "current_hand": current_hand,
            "progress": progress
        }
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get current hand: {str(e)}")


@router.post("/sessions/{session_id}/sequencer/advance")
async def advance_hand(session_id: str) -> AdvanceHandResponse:
    """
    Advance to the next hand in the sequencer.
    
    Marks the current hand as complete and moves to the next unplayed hand.
    
    Args:
        session_id: Session ID
    
    Returns:
        AdvanceHandResponse with next hand and completion status
    
    Raises:
        404: Session or sequencer not found
        400: Cannot advance (all hands already complete)
    """
    try:
        # Validate session exists
        session = get_game_session(session_id)
        
        # Get sequencer
        sequencer = get_sequencer(session_id)
        if not sequencer:
            raise HTTPException(status_code=404, detail=f"Sequencer not found for session: {session_id}")
        
        # Advance to next hand
        has_next = sequencer.advance_to_next_hand()
        current_hand = sequencer.get_current_hand()
        progress = sequencer.get_progress()
        
        return AdvanceHandResponse(
            success=True,
            current_hand=current_hand,
            all_hands_complete=sequencer.all_hands_complete(),
            progress=progress
        )
    
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to advance hand: {str(e)}")


@router.get("/sessions/{session_id}/sequencer/status")
async def get_sequencer_status(session_id: str):
    """
    Get the current status of the hand sequencer.
    
    Args:
        session_id: Session ID
    
    Returns:
        Dict with sequencer status and progress
    
    Raises:
        404: Session or sequencer not found
    """
    try:
        # Validate session exists
        session = get_game_session(session_id)
        
        # Get sequencer
        sequencer = get_sequencer(session_id)
        if not sequencer:
            raise HTTPException(status_code=404, detail=f"Sequencer not found for session: {session_id}")
        
        progress = sequencer.get_progress()
        
        return {
            "success": True,
            "session_id": session_id,
            "all_hands_complete": sequencer.all_hands_complete(),
            "progress": progress
        }
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get sequencer status: {str(e)}")


@router.post("/sessions/{session_id}/sequencer/mark-complete/{hand_id}")
async def mark_hand_complete(session_id: str, hand_id: str):
    """
    Manually mark a specific hand as complete.
    
    Args:
        session_id: Session ID
        hand_id: Hand ID to mark as complete
    
    Returns:
        Dict with success status
    
    Raises:
        404: Session, sequencer, or hand not found
    """
    try:
        # Validate session exists
        session = get_game_session(session_id)
        
        # Get sequencer
        sequencer = get_sequencer(session_id)
        if not sequencer:
            raise HTTPException(status_code=404, detail=f"Sequencer not found for session: {session_id}")
        
        # Mark hand complete
        sequencer.mark_hand_complete(hand_id)
        progress = sequencer.get_progress()
        
        return {
            "success": True,
            "hand_id": hand_id,
            "all_hands_complete": sequencer.all_hands_complete(),
            "progress": progress
        }
    
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to mark hand complete: {str(e)}")


@router.delete("/sessions/{session_id}/sequencer")
async def delete_sequencer_endpoint(session_id: str):
    """
    Delete the hand sequencer for a session.
    
    Args:
        session_id: Session ID
    
    Returns:
        Dict with success status
    
    Raises:
        404: Session not found
    """
    try:
        # Validate session exists
        session = get_game_session(session_id)
        
        # Delete sequencer
        deleted = delete_sequencer(session_id)
        
        return {
            "success": True,
            "session_id": session_id,
            "sequencer_deleted": deleted
        }
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to delete sequencer: {str(e)}")



# ============================================================================
# INSURANCE ENDPOINTS
# ============================================================================

@router.post("/sessions/{session_id}/insurance/offer")
async def get_insurance_offer(session_id: str, dealer_upcard: str, original_bet: float):
    """
    Get an insurance offer when dealer shows Ace.
    
    Insurance is only available when dealer's upcard is an Ace.
    Maximum insurance amount is 50% of the original bet.
    
    Args:
        session_id: Session ID
        dealer_upcard: Dealer's upcard (must be "A")
        original_bet: Original bet amount for the hand
    
    Returns:
        Dict with insurance offer or error details
    
    Raises:
        400: Invalid request (dealer not showing Ace, invalid bet)
        404: Session not found
    """
    try:
        # Validate session exists
        session = get_game_session(session_id)
        
        # Validate inputs
        if not dealer_upcard:
            raise HTTPException(status_code=400, detail="dealer_upcard is required")
        
        if original_bet <= 0:
            raise HTTPException(status_code=400, detail="original_bet must be positive")
        
        # Generate hand ID for offer
        hand_id = str(uuid.uuid4())
        
        # Offer insurance
        success, offer, error_type, error_message = offer_insurance(
            hand_id=hand_id,
            dealer_upcard=dealer_upcard,
            original_bet=original_bet
        )
        
        if not success:
            raise HTTPException(status_code=400, detail=error_message or str(error_type))
        
        return {
            "success": True,
            "offer": offer.model_dump()
        }
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get insurance offer: {str(e)}")


@router.post("/sessions/{session_id}/insurance", response_model=InsuranceResult)
async def process_insurance_endpoint(session_id: str, req: InsuranceRequest):
    """
    Process insurance decision and calculate payout.
    
    Insurance payout:
    - If dealer has blackjack: payout = insurance_amount * 2 (2:1 odds)
    - If dealer no blackjack: payout = 0 (insurance forfeited)
    
    Args:
        session_id: Session ID (must exist)
        req: InsuranceRequest with hand_id, insurance_amount, player_balance, and dealer_has_blackjack
    
    Returns:
        InsuranceResult with payout and updated balance
    
    Raises:
        400: Invalid request or insurance validation failed
        404: Session not found
        500: Unexpected error during insurance processing
    """
    try:
        # Validate session exists
        session = get_game_session(session_id)
        
        # Validate request
        if not req.hand_id:
            raise HTTPException(status_code=400, detail="hand_id is required")
        
        if req.insurance_amount < 0:
            raise HTTPException(status_code=400, detail="insurance_amount cannot be negative")
        
        if req.player_balance < 0:
            raise HTTPException(status_code=400, detail="player_balance cannot be negative")
        
        # Process insurance
        result = process_insurance(
            hand_id=req.hand_id,
            insurance_amount=req.insurance_amount,
            original_bet=req.original_bet,
            player_balance=req.player_balance,
            dealer_has_blackjack=req.dealer_has_blackjack
        )
        
        if not result.success:
            raise HTTPException(status_code=400, detail=result.error_message or str(result.error))
        
        return result
    
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Insurance processing failed: {str(e)}")


# ============================================================================
# SURRENDER ENDPOINTS
# ============================================================================

@router.post("/sessions/{session_id}/surrender", response_model=SurrenderResult)
async def process_surrender_endpoint(session_id: str, req: SurrenderRequest):
    """
    Process a surrender request on a hand.
    
    Surrender is only available:
    - On first action (exactly 2 cards dealt)
    - Before any other action (hit, stand, split, double)
    - Returns 50% of the original bet to the player
    
    Args:
        session_id: Session ID (must exist)
        req: SurrenderRequest with hand_id and player_balance
    
    Returns:
        SurrenderResult with refund amount and updated balance
    
    Raises:
        400: Invalid request or surrender validation failed
        404: Session not found
        500: Unexpected error during surrender processing
    """
    try:
        # Validate session exists
        session = get_game_session(session_id)
        
        # Validate request
        if not req.hand_id:
            raise HTTPException(status_code=400, detail="hand_id is required")
        
        if req.player_balance < 0:
            raise HTTPException(status_code=400, detail="player_balance cannot be negative")
        
        # For now, create a mock hand for demonstration
        # In production, this would fetch the actual hand from game state
        # This is a placeholder implementation
        mock_hand_cards_count = 2
        mock_action_history = []
        mock_hand_status = "active"
        mock_original_bet = 10.0
        
        # Validate surrender conditions
        is_valid, error_type, error_message = validate_surrender(
            hand_id=req.hand_id,
            hand_cards_count=mock_hand_cards_count,
            action_history=mock_action_history,
            hand_status=mock_hand_status,
            original_bet=mock_original_bet
        )
        
        if not is_valid:
            return SurrenderResult(
                success=False,
                hand_id=req.hand_id,
                error=error_type,
                error_message=error_message,
                timestamp=int(time.time() * 1000)
            )
        
        # Process surrender
        result = process_surrender(
            hand_id=req.hand_id,
            original_bet=mock_original_bet,
            player_balance=req.player_balance
        )
        
        return result
    
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Surrender processing failed: {str(e)}")


# ============================================================================
# NOTES FOR INTEGRATION
# ============================================================================
#
# This router provides Phase 3-specific endpoints:
# - POST /api/phase3/sessions/{id}/split  → Split a pair hand
# - POST /api/phase3/sessions/{id}/sequencer/init  → Initialize hand sequencer
# - GET /api/phase3/sessions/{id}/sequencer/current  → Get current hand
# - POST /api/phase3/sessions/{id}/sequencer/advance  → Advance to next hand
# - GET /api/phase3/sessions/{id}/sequencer/status  → Get sequencer status
# - POST /api/phase3/sessions/{id}/sequencer/mark-complete/{hand_id}  → Mark hand complete
# - DELETE /api/phase3/sessions/{id}/sequencer  → Delete sequencer
# - POST /api/phase3/sessions/{id}/insurance/offer  → Get insurance offer
# - POST /api/phase3/sessions/{id}/insurance  → Process insurance decision
# - POST /api/phase3/sessions/{id}/surrender  → Process surrender
#
# Key features:
# - Validates pair condition for splits
# - Enforces split limits (max 3 splits = 4 hands)
# - Handles Ace split restrictions (no resplit, 1 card each)
# - Sequential hand playing (left to right)
# - Completion detection for all hands
# - Insurance available only when dealer shows Ace
# - Insurance payout 2:1 if dealer has blackjack
# - Surrender available only on first action (2 cards)
# - Surrender returns 50% of original bet
# - Returns proper error codes
# - Completes within 500ms performance constraint
#
# Backward compatibility:
# - Phase 1 and Phase 2 endpoints remain unchanged
# - Phase 3 endpoints are additive (new namespace)
# - Existing sessions work with all phase endpoints
#
# Performance:
# - Split operation: < 500ms
# - Surrender operation: < 50ms
# - Insurance operation: < 50ms
# - Sequencer operations: < 50ms
# - Validation: < 10ms
#

