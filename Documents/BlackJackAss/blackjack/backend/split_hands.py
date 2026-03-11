"""Split hands backend infrastructure for Phase 3"""
from pydantic import BaseModel, Field
from typing import Optional, List
from enum import Enum
import time


# ============================================================================
# ENUMS
# ============================================================================

class SplitErrorType(str, Enum):
    """Error types for split operations"""
    NOT_A_PAIR = "NOT_A_PAIR"
    SPLIT_LIMIT_EXCEEDED = "SPLIT_LIMIT_EXCEEDED"
    ACE_RESPLIT_NOT_ALLOWED = "ACE_RESPLIT_NOT_ALLOWED"
    INSUFFICIENT_BALANCE = "INSUFFICIENT_BALANCE"
    INVALID_HAND_STATE = "INVALID_HAND_STATE"


class HandStatus(str, Enum):
    """Status of a hand"""
    ACTIVE = "active"
    STAND = "stand"
    BUST = "bust"
    BLACKJACK = "blackjack"
    SURRENDERED = "surrendered"


# ============================================================================
# DATA MODELS
# ============================================================================

class Card(BaseModel):
    """Represents a single card"""
    rank: str = Field(..., description="Card rank: 2-9, T, J, Q, K, A")
    suit: str = Field(..., description="Card suit: H, D, C, S")
    
    def __str__(self) -> str:
        return f"{self.rank}{self.suit}"


class Hand(BaseModel):
    """Represents a single hand (original or split)"""
    hand_id: str = Field(..., description="Unique hand identifier")
    cards: List[Card] = Field(default_factory=list, description="Cards in this hand")
    bet: float = Field(..., gt=0, description="Bet amount for this hand")
    status: HandStatus = Field(default=HandStatus.ACTIVE, description="Current hand status")
    split_depth: int = Field(default=0, description="Number of times this hand has been split (0 for original)")
    is_ace_split: bool = Field(default=False, description="True if this hand resulted from splitting Aces")


class SplitRequest(BaseModel):
    """Request to split a hand"""
    session_id: str = Field(..., description="Session ID")
    hand_id: str = Field(..., description="Hand ID to split")
    player_balance: float = Field(..., ge=0, description="Current player balance")


class SplitResponse(BaseModel):
    """Response after splitting a hand"""
    success: bool = Field(..., description="Whether split was successful")
    split_hands: Optional[List[Hand]] = Field(None, description="The two resulting hands after split")
    new_balance: Optional[float] = Field(None, description="Player balance after split bet deduction")
    timestamp: int = Field(default_factory=lambda: int(time.time() * 1000), description="Timestamp in milliseconds")
    error: Optional[SplitErrorType] = Field(None, description="Error type if split failed")
    error_message: Optional[str] = Field(None, description="Human-readable error message")


# ============================================================================
# VALIDATION FUNCTIONS
# ============================================================================

def _normalize_rank(rank: str) -> str:
    """Normalize card rank for comparison (face cards to 10-value)"""
    if rank in ("J", "Q", "K"):
        return "10"
    return rank


def _is_pair(cards: List[Card]) -> bool:
    """Check if two cards form a pair (equal rank)"""
    if len(cards) != 2:
        return False
    return _normalize_rank(cards[0].rank) == _normalize_rank(cards[1].rank)


def _is_ace_pair(cards: List[Card]) -> bool:
    """Check if two cards are both Aces"""
    if len(cards) != 2:
        return False
    return cards[0].rank == "A" and cards[1].rank == "A"


def validate_split_conditions(
    hand: Hand,
    player_balance: float,
    max_splits: int = 3,
    allow_resplit_aces: bool = False
) -> tuple[bool, Optional[SplitErrorType], Optional[str]]:
    """
    Validate if a hand can be split.
    
    Args:
        hand: The hand to validate for splitting
        player_balance: Current player balance
        max_splits: Maximum number of splits allowed (default 3, resulting in 4 hands)
        allow_resplit_aces: Whether Aces can be resplit (default False)
    
    Returns:
        Tuple of (is_valid, error_type, error_message)
    """
    # Rule 1: Hand must be in valid state for split
    if hand.status != HandStatus.ACTIVE:
        return False, SplitErrorType.INVALID_HAND_STATE, f"Hand not in valid state for split (status: {hand.status})"
    
    # Rule 2: Check split count limit (max_splits means max 3 splits = 4 hands total)
    if hand.split_depth >= max_splits:
        return False, SplitErrorType.SPLIT_LIMIT_EXCEEDED, f"Maximum {max_splits} splits allowed"
    
    # Rule 3: Ace split restrictions (check before pair validation since split aces have 1 card)
    if hand.is_ace_split and hand.split_depth > 0 and not allow_resplit_aces:
        return False, SplitErrorType.ACE_RESPLIT_NOT_ALLOWED, "Cannot resplit Aces"
    
    # Rule 4: Must be a pair
    if not _is_pair(hand.cards):
        return False, SplitErrorType.NOT_A_PAIR, "Cannot split non-pair hand"
    
    # Rule 5: Sufficient balance for split bet
    if player_balance < hand.bet:
        return False, SplitErrorType.INSUFFICIENT_BALANCE, f"Insufficient balance for split bet (need {hand.bet}, have {player_balance})"
    
    return True, None, None


# ============================================================================
# SPLIT OPERATION
# ============================================================================

def handle_split(
    hand: Hand,
    new_hand_id_1: str,
    new_hand_id_2: str,
    player_balance: float,
    max_splits: int = 3,
    allow_resplit_aces: bool = False
) -> SplitResponse:
    """
    Handle a split operation on a hand.
    
    Creates two new hands from the original pair, each with:
    - One card from the original pair
    - Equal bet amount to the original
    - Incremented split_depth
    - Marked as ace_split if splitting Aces
    
    Args:
        hand: The hand to split (must be a pair)
        new_hand_id_1: ID for first split hand
        new_hand_id_2: ID for second split hand
        player_balance: Current player balance
        max_splits: Maximum number of splits allowed
        allow_resplit_aces: Whether Aces can be resplit
    
    Returns:
        SplitResponse with split hands or error details
    """
    # Validate split conditions
    is_valid, error_type, error_message = validate_split_conditions(
        hand, player_balance, max_splits, allow_resplit_aces
    )
    
    if not is_valid:
        return SplitResponse(
            success=False,
            error=error_type,
            error_message=error_message
        )
    
    # Create two new hands from the pair
    is_ace_split = _is_ace_pair(hand.cards)
    
    split_hand_1 = Hand(
        hand_id=new_hand_id_1,
        cards=[hand.cards[0]],  # First card from original pair
        bet=hand.bet,
        status=HandStatus.ACTIVE,
        split_depth=hand.split_depth + 1,
        is_ace_split=is_ace_split
    )
    
    split_hand_2 = Hand(
        hand_id=new_hand_id_2,
        cards=[hand.cards[1]],  # Second card from original pair
        bet=hand.bet,
        status=HandStatus.ACTIVE,
        split_depth=hand.split_depth + 1,
        is_ace_split=is_ace_split
    )
    
    # Calculate new balance (deduct bet for second hand)
    new_balance = player_balance - hand.bet
    
    return SplitResponse(
        success=True,
        split_hands=[split_hand_1, split_hand_2],
        new_balance=new_balance,
        timestamp=int(time.time() * 1000)
    )
