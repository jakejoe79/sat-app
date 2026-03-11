"""Insurance backend infrastructure for Phase 3"""
from pydantic import BaseModel, Field
from typing import Optional
from enum import Enum
import time


# ============================================================================
# ENUMS
# ============================================================================

class InsuranceErrorType(str, Enum):
    """Error types for insurance operations"""
    DEALER_NOT_SHOWING_ACE = "DEALER_NOT_SHOWING_ACE"
    INSURANCE_AMOUNT_EXCEEDS_LIMIT = "INSURANCE_AMOUNT_EXCEEDS_LIMIT"
    INSUFFICIENT_BALANCE = "INSUFFICIENT_BALANCE"
    INSURANCE_ALREADY_TAKEN = "INSURANCE_ALREADY_TAKEN"
    INVALID_HAND_STATE = "INVALID_HAND_STATE"


# ============================================================================
# DATA MODELS
# ============================================================================

class InsuranceOffer(BaseModel):
    """Insurance offer presented to player when dealer shows Ace"""
    hand_id: str = Field(..., description="Hand ID for which insurance is offered")
    dealer_upcard: str = Field(..., description="Dealer's upcard (must be Ace)")
    original_bet: float = Field(..., gt=0, description="Original bet amount for this hand")
    max_insurance_amount: float = Field(..., gt=0, description="Maximum insurance amount (50% of original bet)")
    timestamp: int = Field(default_factory=lambda: int(time.time() * 1000), description="Timestamp in milliseconds")


class InsuranceRequest(BaseModel):
    """Request to take or decline insurance"""
    session_id: str = Field(..., description="Session ID")
    hand_id: str = Field(..., description="Hand ID for insurance")
    insurance_amount: float = Field(..., ge=0, description="Insurance amount (0 to decline)")
    original_bet: float = Field(..., gt=0, description="Original bet amount for the hand")
    player_balance: float = Field(..., ge=0, description="Current player balance")
    dealer_has_blackjack: bool = Field(..., description="Whether dealer has blackjack")


class InsuranceResult(BaseModel):
    """Result of insurance decision"""
    success: bool = Field(..., description="Whether insurance was processed successfully")
    hand_id: Optional[str] = Field(None, description="Hand ID for which insurance was processed")
    insurance_amount: Optional[float] = Field(None, description="Insurance amount taken")
    dealer_has_blackjack: Optional[bool] = Field(None, description="Whether dealer has blackjack")
    payout: Optional[float] = Field(None, description="Insurance payout (positive for win, 0 for loss)")
    new_balance: Optional[float] = Field(None, description="Player balance after insurance settlement")
    timestamp: int = Field(default_factory=lambda: int(time.time() * 1000), description="Timestamp in milliseconds")
    error: Optional[InsuranceErrorType] = Field(None, description="Error type if insurance failed")
    error_message: Optional[str] = Field(None, description="Human-readable error message")


# ============================================================================
# VALIDATION FUNCTIONS
# ============================================================================

def validate_insurance_offer(
    dealer_upcard: str,
    original_bet: float
) -> tuple[bool, Optional[InsuranceErrorType], Optional[str]]:
    """
    Validate if insurance can be offered.
    
    Insurance is only available when dealer shows an Ace.
    
    Args:
        dealer_upcard: Dealer's upcard
        original_bet: Original bet amount for the hand
    
    Returns:
        Tuple of (is_valid, error_type, error_message)
    """
    # Rule 1: Dealer must show Ace
    if dealer_upcard != "A":
        return False, InsuranceErrorType.DEALER_NOT_SHOWING_ACE, "Insurance only available when dealer shows Ace"
    
    # Rule 2: Original bet must be positive
    if original_bet <= 0:
        return False, InsuranceErrorType.INVALID_HAND_STATE, "Original bet must be positive"
    
    return True, None, None


def validate_insurance_amount(
    insurance_amount: float,
    original_bet: float,
    player_balance: float
) -> tuple[bool, Optional[InsuranceErrorType], Optional[str]]:
    """
    Validate insurance amount.
    
    Insurance amount must:
    - Not exceed 50% of original bet
    - Not exceed player's current balance
    - Be non-negative
    
    Args:
        insurance_amount: Proposed insurance amount
        original_bet: Original bet amount for the hand
        player_balance: Current player balance
    
    Returns:
        Tuple of (is_valid, error_type, error_message)
    """
    # Rule 1: Insurance amount must be non-negative
    if insurance_amount < 0:
        return False, InsuranceErrorType.INSURANCE_AMOUNT_EXCEEDS_LIMIT, "Insurance amount cannot be negative"
    
    # Rule 2: Insurance amount cannot exceed 50% of original bet
    max_insurance = original_bet * 0.5
    if insurance_amount > max_insurance:
        return False, InsuranceErrorType.INSURANCE_AMOUNT_EXCEEDS_LIMIT, f"Insurance amount cannot exceed {max_insurance} (50% of {original_bet})"
    
    # Rule 3: Player must have sufficient balance
    if insurance_amount > player_balance:
        return False, InsuranceErrorType.INSUFFICIENT_BALANCE, f"Insufficient balance for insurance (need {insurance_amount}, have {player_balance})"
    
    return True, None, None


# ============================================================================
# INSURANCE OPERATIONS
# ============================================================================

def offer_insurance(
    hand_id: str,
    dealer_upcard: str,
    original_bet: float
) -> tuple[bool, Optional[InsuranceOffer], Optional[InsuranceErrorType], Optional[str]]:
    """
    Offer insurance to player when dealer shows Ace.
    
    Args:
        hand_id: Hand ID for which to offer insurance
        dealer_upcard: Dealer's upcard
        original_bet: Original bet amount for this hand
    
    Returns:
        Tuple of (success, offer, error_type, error_message)
    """
    # Validate offer conditions
    is_valid, error_type, error_message = validate_insurance_offer(dealer_upcard, original_bet)
    
    if not is_valid:
        return False, None, error_type, error_message
    
    # Create insurance offer
    max_insurance_amount = original_bet * 0.5
    offer = InsuranceOffer(
        hand_id=hand_id,
        dealer_upcard=dealer_upcard,
        original_bet=original_bet,
        max_insurance_amount=max_insurance_amount,
        timestamp=int(time.time() * 1000)
    )
    
    return True, offer, None, None


def process_insurance(
    hand_id: str,
    insurance_amount: float,
    original_bet: float,
    player_balance: float,
    dealer_has_blackjack: bool
) -> InsuranceResult:
    """
    Process insurance decision and calculate payout.
    
    Insurance payout:
    - If dealer has blackjack: payout = insurance_amount * 2 (2:1 odds)
    - If dealer no blackjack: payout = 0 (insurance forfeited)
    
    Args:
        hand_id: Hand ID for insurance
        insurance_amount: Insurance amount taken (0 to decline)
        original_bet: Original bet amount for this hand
        player_balance: Current player balance
        dealer_has_blackjack: Whether dealer has blackjack
    
    Returns:
        InsuranceResult with payout and updated balance
    """
    # If insurance_amount is 0, player declined insurance
    if insurance_amount == 0:
        return InsuranceResult(
            success=True,
            hand_id=hand_id,
            insurance_amount=0,
            dealer_has_blackjack=dealer_has_blackjack,
            payout=0,
            new_balance=player_balance,
            timestamp=int(time.time() * 1000)
        )
    
    # Validate insurance amount
    is_valid, error_type, error_message = validate_insurance_amount(
        insurance_amount, original_bet, player_balance
    )
    
    if not is_valid:
        return InsuranceResult(
            success=False,
            hand_id=hand_id,
            error=error_type,
            error_message=error_message,
            timestamp=int(time.time() * 1000)
        )
    
    # Calculate payout based on dealer's hole card
    if dealer_has_blackjack:
        # 2:1 payout if dealer has blackjack
        payout = insurance_amount * 2
    else:
        # Insurance forfeited if dealer no blackjack
        payout = 0
    
    # Calculate new balance
    # Deduct insurance amount, then add payout
    new_balance = player_balance - insurance_amount + payout
    
    return InsuranceResult(
        success=True,
        hand_id=hand_id,
        insurance_amount=insurance_amount,
        dealer_has_blackjack=dealer_has_blackjack,
        payout=payout,
        new_balance=new_balance,
        timestamp=int(time.time() * 1000)
    )


def validate_insurance(
    hand_id: str,
    dealer_upcard: str,
    original_bet: float,
    insurance_amount: float,
    player_balance: float
) -> tuple[bool, Optional[InsuranceErrorType], Optional[str]]:
    """
    Comprehensive validation for insurance request.
    
    Combines offer validation and amount validation.
    
    Args:
        hand_id: Hand ID for insurance
        dealer_upcard: Dealer's upcard
        original_bet: Original bet amount
        insurance_amount: Proposed insurance amount
        player_balance: Current player balance
    
    Returns:
        Tuple of (is_valid, error_type, error_message)
    """
    # Validate offer conditions
    is_valid, error_type, error_message = validate_insurance_offer(dealer_upcard, original_bet)
    if not is_valid:
        return False, error_type, error_message
    
    # Validate amount (if insurance_amount > 0)
    if insurance_amount > 0:
        is_valid, error_type, error_message = validate_insurance_amount(
            insurance_amount, original_bet, player_balance
        )
        if not is_valid:
            return False, error_type, error_message
    
    return True, None, None
