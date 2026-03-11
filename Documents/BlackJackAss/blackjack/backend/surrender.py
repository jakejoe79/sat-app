"""Surrender backend infrastructure for Phase 3"""
from pydantic import BaseModel, Field
from typing import Optional, List
from enum import Enum
import time


# ============================================================================
# ENUMS
# ============================================================================

class SurrenderErrorType(str, Enum):
    """Error types for surrender operations"""
    NOT_FIRST_ACTION = "NOT_FIRST_ACTION"
    INVALID_CARD_COUNT = "INVALID_CARD_COUNT"
    HAND_ALREADY_ACTED = "HAND_ALREADY_ACTED"
    INVALID_HAND_STATE = "INVALID_HAND_STATE"
    INSUFFICIENT_BALANCE = "INSUFFICIENT_BALANCE"


# ============================================================================
# DATA MODELS
# ============================================================================

class SurrenderRequest(BaseModel):
    """Request to surrender a hand"""
    session_id: str = Field(..., description="Session ID")
    hand_id: str = Field(..., description="Hand ID to surrender")
    player_balance: float = Field(..., ge=0, description="Current player balance")


class SurrenderResult(BaseModel):
    """Result of surrender operation"""
    success: bool = Field(..., description="Whether surrender was successful")
    hand_id: Optional[str] = Field(None, description="Hand ID that was surrendered")
    refund_amount: Optional[float] = Field(None, description="Amount refunded (50% of original bet)")
    new_balance: Optional[float] = Field(None, description="Player balance after refund")
    timestamp: int = Field(default_factory=lambda: int(time.time() * 1000), description="Timestamp in milliseconds")
    error: Optional[SurrenderErrorType] = Field(None, description="Error type if surrender failed")
    error_message: Optional[str] = Field(None, description="Human-readable error message")


# ============================================================================
# VALIDATION FUNCTIONS
# ============================================================================

def can_surrender(
    hand_cards_count: int,
    action_history: List[str]
) -> tuple[bool, Optional[SurrenderErrorType], Optional[str]]:
    """
    Check if a hand can be surrendered.
    
    Surrender is only available:
    - On first action (exactly 2 cards dealt)
    - Before any other action (hit, stand, split, double)
    
    Args:
        hand_cards_count: Number of cards in the hand
        action_history: List of actions taken on this hand
    
    Returns:
        Tuple of (can_surrender, error_type, error_message)
    """
    # Rule 1: Must have exactly 2 cards (first action)
    if hand_cards_count != 2:
        return False, SurrenderErrorType.INVALID_CARD_COUNT, f"Surrender only available with 2 cards (current: {hand_cards_count})"
    
    # Rule 2: No previous actions allowed
    if len(action_history) > 0:
        return False, SurrenderErrorType.HAND_ALREADY_ACTED, "Cannot surrender after taking other actions"
    
    return True, None, None


def validate_surrender(
    hand_id: str,
    hand_cards_count: int,
    action_history: List[str],
    hand_status: str,
    original_bet: float
) -> tuple[bool, Optional[SurrenderErrorType], Optional[str]]:
    """
    Comprehensive validation for surrender request.
    
    Args:
        hand_id: Hand ID to surrender
        hand_cards_count: Number of cards in the hand
        action_history: List of actions taken on this hand
        hand_status: Current hand status (should be 'active')
        original_bet: Original bet amount for this hand
    
    Returns:
        Tuple of (is_valid, error_type, error_message)
    """
    # Rule 1: Hand must be active
    if hand_status != "active":
        return False, SurrenderErrorType.INVALID_HAND_STATE, f"Hand not in valid state for surrender (status: {hand_status})"
    
    # Rule 2: Original bet must be positive
    if original_bet <= 0:
        return False, SurrenderErrorType.INVALID_HAND_STATE, "Original bet must be positive"
    
    # Rule 3: Check if surrender is allowed
    is_allowed, error_type, error_message = can_surrender(hand_cards_count, action_history)
    if not is_allowed:
        return False, error_type, error_message
    
    return True, None, None


# ============================================================================
# SURRENDER OPERATIONS
# ============================================================================

def process_surrender(
    hand_id: str,
    original_bet: float,
    player_balance: float
) -> SurrenderResult:
    """
    Process a surrender operation.
    
    Surrender returns 50% of the original bet to the player.
    
    Args:
        hand_id: Hand ID being surrendered
        original_bet: Original bet amount for this hand
        player_balance: Current player balance
    
    Returns:
        SurrenderResult with refund amount and updated balance
    """
    # Calculate refund (50% of original bet)
    refund_amount = original_bet * 0.5
    
    # Calculate new balance
    new_balance = player_balance + refund_amount
    
    return SurrenderResult(
        success=True,
        hand_id=hand_id,
        refund_amount=refund_amount,
        new_balance=new_balance,
        timestamp=int(time.time() * 1000)
    )
