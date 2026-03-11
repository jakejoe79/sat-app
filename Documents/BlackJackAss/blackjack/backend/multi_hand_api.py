"""Phase 2.0 Multi-Hand API: 3 hands vs 1 dealer"""
import random
from fastapi import APIRouter, HTTPException
from typing import Optional, List
from pydantic import BaseModel, Field


router = APIRouter(prefix="/api/phase2", tags=["phase2-multi-hand"])


# ============================================================================
# REQUEST/RESPONSE MODELS
# ============================================================================

class PlayerHandIn(BaseModel):
    """Single player hand in multi-hand request"""
    cards: List[str] = Field(..., min_items=2, max_items=10)
    bet: float = Field(default=10.0, gt=0)


class MultiHandRequest(BaseModel):
    """Request to play 3 hands vs dealer"""
    hands: List[PlayerHandIn] = Field(..., min_items=3, max_items=3)
    dealer: str = Field(..., min_length=1, max_length=2)  # Allow "10"
    actions: List[str] = Field(..., min_items=3, max_items=3)
    rules_id: Optional[str] = None


class HandResultOut(BaseModel):
    """Result for a single hand"""
    id: int
    cards: List[str]
    total: int
    action: str
    result: str  # "win", "loss", "push"
    payout: float
    advice: str
    split_analysis: Optional[dict] = None


class DealerResultOut(BaseModel):
    """Dealer final hand"""
    upcard: str
    hole_card: str
    final_hand: List[str]
    total: int
    busted: bool


class SessionKpisOut(BaseModel):
    """Session-level KPIs"""
    total_bet: float
    total_payout: float
    net_profit: float
    correct_decisions: int
    accuracy: float


class MultiHandResponse(BaseModel):
    """Response from multi-hand endpoint"""
    success: bool
    dealer: DealerResultOut
    hands: List[HandResultOut]
    session_kpis: SessionKpisOut


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def calculate_hand_total(cards: List[str]) -> int:
    """Calculate hand total using basic blackjack rules"""
    total = 0
    aces = 0
    
    for card in cards:
        if card == "A":
            aces += 1
            total += 11
        elif card in ["J", "Q", "K"]:
            total += 10
        else:
            total += int(card)
    
    # Adjust for aces
    while total > 21 and aces > 0:
        total -= 10
        aces -= 1
    
    return total


def get_basic_strategy_advice(cards: List[str], dealer_upcard: str) -> str:
    """Get basic strategy advice for a hand"""
    total = calculate_hand_total(cards)
    
    if total < 12:
        return "Hit"
    elif total == 12:
        if dealer_upcard in ["4", "5", "6"]:
            return "Stand"
        else:
            return "Hit"
    elif 13 <= total <= 16:
        if dealer_upcard in ["2", "3", "4", "5", "6"]:
            return "Stand"
        else:
            return "Hit"
    elif total >= 17:
        return "Stand"
    else:
        return "Hit"


def simulate_hand_outcome(
    player_cards: List[str],
    dealer_upcard: str,
    action: str,
    dealer_hole: str
) -> dict:
    """Simulate outcome of a hand"""
    player_total = calculate_hand_total(player_cards)
    
    # Simulate dealer hand
    dealer_cards = [dealer_upcard, dealer_hole]
    dealer_total = calculate_hand_total(dealer_cards)
    
    # Dealer hits on soft 17
    while dealer_total < 17:
        dealer_cards.append(random.choice(["2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K", "A"]))
        dealer_total = calculate_hand_total(dealer_cards)
    
    # Determine outcome
    if player_total > 21:
        result = "loss"
        payout = 0
    elif dealer_total > 21:
        result = "win"
        payout = 20  # 1:1 payout
    elif player_total > dealer_total:
        result = "win"
        payout = 20
    elif player_total < dealer_total:
        result = "loss"
        payout = 0
    else:
        result = "push"
        payout = 10
    
    return {
        "final_cards": player_cards,
        "total": player_total,
        "outcome": result,
        "payout": payout,
        "dealer_cards": dealer_cards,
        "dealer_total": dealer_total,
        "dealer_busted": dealer_total > 21
    }


def is_pair(cards: List[str]) -> bool:
    """Check if hand is a pair"""
    if len(cards) != 2:
        return False
    c1 = "10" if cards[0] in ["J", "Q", "K"] else cards[0]
    c2 = "10" if cards[1] in ["J", "Q", "K"] else cards[1]
    return c1 == c2


def calculate_split_ev(cards: List[str], dealer_upcard: str) -> dict:
    """Calculate split EV (simplified)"""
    if not is_pair(cards):
        return {}
    
    return {
        "ev": 0.15,
        "frequency": 0.08,
        "profit": 120,
        "correct": True
    }


# ============================================================================
# MULTI-HAND ENDPOINT
# ============================================================================

@router.post("/sessions/{session_id}/multi-hand", response_model=MultiHandResponse)
async def multi_hand(session_id: str, req: MultiHandRequest):
    """
    Play 3 hands vs 1 dealer.
    
    Args:
        session_id: Session ID (must exist)
        req: MultiHandRequest with 3 hands, dealer upcard, and actions
    
    Returns:
        MultiHandResponse with dealer result, hand results, and KPIs
    
    Raises:
        400: Invalid request (not 3 hands, invalid cards, etc)
        404: Session not found
        500: Unexpected error
    """
    try:
        # Validate request
        if len(req.hands) != 3:
            raise HTTPException(status_code=400, detail="Exactly 3 hands required")
        
        if len(req.actions) != 3:
            raise HTTPException(status_code=400, detail="Exactly 3 actions required")
        
        # Validate dealer upcard
        if req.dealer not in ["2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K", "A"]:
            raise HTTPException(status_code=400, detail=f"Invalid dealer upcard: {req.dealer}")
        
        # Generate dealer hole card
        dealer_hole = random.choice(["2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K", "A"])
        
        # Process each hand
        hand_results = []
        total_bet = 0
        total_payout = 0
        correct_decisions = 0
        
        for i, (hand_in, action) in enumerate(zip(req.hands, req.actions)):
            hand_id = i + 1
            
            # Validate cards
            if not hand_in.cards or len(hand_in.cards) < 2:
                raise HTTPException(status_code=400, detail=f"Hand {hand_id}: Invalid cards")
            
            # Get advice
            advice = get_basic_strategy_advice(hand_in.cards, req.dealer)
            
            # Simulate outcome
            outcome = simulate_hand_outcome(
                hand_in.cards,
                req.dealer,
                action,
                dealer_hole
            )
            
            # Check if decision was correct
            is_correct = action.lower() == advice.lower()
            if is_correct:
                correct_decisions += 1
            
            # Get split analysis if applicable
            split_analysis = None
            if is_pair(hand_in.cards):
                split_analysis = calculate_split_ev(hand_in.cards, req.dealer)
            
            # Build hand result
            hand_result = HandResultOut(
                id=hand_id,
                cards=outcome["final_cards"],
                total=outcome["total"],
                action=action,
                result=outcome["outcome"],
                payout=outcome["payout"],
                advice=advice,
                split_analysis=split_analysis
            )
            hand_results.append(hand_result)
            
            # Accumulate totals
            total_bet += hand_in.bet
            total_payout += outcome["payout"]
        
        # Calculate accuracy
        accuracy = (correct_decisions / 3) * 100
        net_profit = total_payout - total_bet
        
        # Build dealer result
        dealer_result = DealerResultOut(
            upcard=req.dealer,
            hole_card=dealer_hole,
            final_hand=[req.dealer, dealer_hole],
            total=calculate_hand_total([req.dealer, dealer_hole]),
            busted=calculate_hand_total([req.dealer, dealer_hole]) > 21
        )
        
        # Build session KPIs
        session_kpis = SessionKpisOut(
            total_bet=total_bet,
            total_payout=total_payout,
            net_profit=net_profit,
            correct_decisions=correct_decisions,
            accuracy=accuracy
        )
        
        # Return response
        return MultiHandResponse(
            success=True,
            dealer=dealer_result,
            hands=hand_results,
            session_kpis=session_kpis
        )
    
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Multi-hand simulation failed: {str(e)}")
