"""Phase 1 Blackjack Engine: Hand resolution, dealer play, settlement"""
from typing import Tuple, List, Optional, Callable
from enum import Enum
from dataclasses import dataclass
from rules import RulesPreset, get_rules, SurrenderType, Action, allowed_actions, HandState
import uuid


class CardValue(Enum):
    """Card rank to numeric value"""
    TWO = 2
    THREE = 3
    FOUR = 4
    FIVE = 5
    SIX = 6
    SEVEN = 7
    EIGHT = 8
    NINE = 9
    TEN = 10
    JACK = 10
    QUEEN = 10
    KING = 10
    ACE = 11


class HandOutcome(Enum):
    """Possible hand outcomes"""
    WIN = "WIN"
    LOSS = "LOSS"
    PUSH = "PUSH"
    BJ = "BJ"  # Player blackjack (21 on 2 cards)


@dataclass(slots=True)
class ResolvedHand:
    """
    Immutable representation of a resolved hand (after all actions).
    
    Used internally by resolve_round() and converted to HandResolvedEvent
    for ingestion into the stats aggregator.
    """
    round_id: str  # UUID shared by all hands in a round
    hand_id: str  # UUID unique to this hand
    split_index: int  # 0 for first hand, 1 for second, etc.
    total_split_hands: int  # Total number of hands in this round
    
    player_cards: List[str]  # Final cards after all actions
    final_action: str  # "HIT", "STAND", "DOUBLE", "SURRENDER", "BUST"
    outcome: str  # "WIN", "LOSS", "PUSH", "BJ"
    net_units: float  # Profit/loss in units
    bet_units: float  # Bet amount for this hand
    
    is_split_hand: bool  # True if this hand came from a split
    split_depth: int  # 0=original, 1=post-split, 2=post-resplit, etc.


def card_value(card: str) -> int:
    """Convert card string ('2'-'K', 'A') to numeric value"""
    card_map = {
        '2': 2, '3': 3, '4': 4, '5': 5, '6': 6, '7': 7, '8': 8, '9': 9, '10': 10,
        'J': 10, 'Q': 10, 'K': 10, 'A': 11
    }
    if card not in card_map:
        raise ValueError(f"Invalid card: {card}")
    return card_map[card]


def hand_value(cards: List[str]) -> Tuple[int, bool]:
    """
    Calculate hand value and whether it's soft (contains usable ace).
    
    Returns: (value, is_soft)
    - value: 0-21 (or bust if > 21)
    - is_soft: True if hand contains an ace counted as 11
    """
    total = 0
    aces = 0
    
    for card in cards:
        val = card_value(card)
        total += val
        if card == 'A':
            aces += 1
    
    # Adjust for aces: convert from 11 to 1 as needed
    while total > 21 and aces > 0:
        total -= 10
        aces -= 1
    
    is_soft = aces > 0
    return total, is_soft


def player_key(cards: List[str]) -> str:
    """
    Generate player key for strategy lookup.
    
    Examples:
    - [10, 5] -> "HARD_15"
    - [6, 5] -> "HARD_11"
    - [A, 6] -> "SOFT_17"
    - [A, A] -> "PAIR_A"
    - [8, 8] -> "PAIR_8"
    """
    if len(cards) != 2:
        raise ValueError("player_key requires exactly 2 cards")
    
    # Check for pair
    if cards[0] == cards[1]:
        return f"PAIR_{cards[0]}"
    
    value, is_soft = hand_value(cards)
    hand_type = "SOFT" if is_soft else "HARD"
    return f"{hand_type}_{value}"


def dealer_plays(hole_card: str, upcard: str, rules: RulesPreset) -> int:
    """
    Dealer plays out their hand according to rules.
    
    Args:
        hole_card: Dealer's hole card (face-down)
        upcard: Dealer's upcard (face-up)
        rules: RulesPreset with dealer_hits_soft_17 setting
    
    Returns:
        Final dealer hand value (0-21, or > 21 if bust)
    """
    dealer_cards = [upcard, hole_card]
    
    for _ in range(30):  # Hard safety guard
        value, is_soft = hand_value(dealer_cards)
        
        # Stand on 18+ always
        if value > 17:
            return value
        
        # Handle 17
        if value == 17:
            if is_soft and rules.dealer_hits_soft_17:
                dealer_cards.append(draw_card())
                continue
            return value
        
        # 16 or less: hit
        dealer_cards.append(draw_card())
    
    raise RuntimeError(f"dealer_plays exceeded max draws: {dealer_cards}")


def settle_hand(
    player_cards: List[str],
    dealer_upcard: str,
    dealer_hole_card: str,
    player_action: str,
    bet_units: float,
    rules: RulesPreset
) -> Tuple[HandOutcome, float]:
    """
    Settle a single hand (no splits yet).
    
    Payout semantics (netUnits):
    - Regular win: +bet_units
    - Regular loss: -bet_units
    - Push: 0
    - Blackjack win: +rules.blackjack_payout * bet_units (e.g., +1.5 or +1.2)
    - Surrender: -0.5 * bet_units
    
    Args:
        player_cards: Player's final cards after all actions
        dealer_upcard: Dealer's upcard
        dealer_hole_card: Dealer's hole card
        player_action: Final action taken (HIT, STAND, DOUBLE, SURRENDER)
        bet_units: Original bet size
        rules: RulesPreset
    
    Returns:
        (outcome, net_units)
        - outcome: HandOutcome enum
        - net_units: Profit/loss in units (see semantics above)
    """
    player_value, _ = hand_value(player_cards)
    
    # Player bust
    if player_value > 21:
        return HandOutcome.LOSS, -bet_units
    
    # Player blackjack (21 on 2 cards)
    if len(player_cards) == 2 and player_value == 21:
        bj_payout = bet_units * rules.blackjack_payout
        return HandOutcome.BJ, bj_payout
    
    # Dealer plays
    dealer_value = dealer_plays(dealer_hole_card, dealer_upcard, rules)
    
    # Dealer bust
    if dealer_value > 21:
        return HandOutcome.WIN, bet_units
    
    # Compare values
    if player_value > dealer_value:
        return HandOutcome.WIN, bet_units
    elif player_value < dealer_value:
        return HandOutcome.LOSS, -bet_units
    else:
        return HandOutcome.PUSH, 0


def draw_card() -> str:
    """
    Draw a random card from infinite deck (placeholder).
    
    TODO: Replace with shoe model when implemented.
    For now, returns uniform random card from 2-A.
    """
    import random
    cards = ['2', '3', '4', '5', '6', '7', '8', '9', '10', 'J', 'Q', 'K', 'A']
    return random.choice(cards)



def resolve_round(
    initial_player_cards: List[str],
    dealer_upcard: str,
    dealer_hole_card: str,
    actions: Optional[List[str]] = None,
    bet_units: float = 1.0,
    rules: RulesPreset = None,
    draw_fn: Optional[Callable[[], str]] = None,
    action_provider: Optional[Callable[[HandState], Action]] = None,
) -> List[ResolvedHand]:
    """
    Resolve a complete round (including splits/doubles/surrenders).
    
    This is the core Phase 2 engine function. It processes a sequence of actions
    on an initial hand, handling splits, doubles, and surrenders, and returns
    a list of resolved hands (one per final subhand).
    
    Args:
        initial_player_cards: Initial 2 cards dealt to player
        dealer_upcard: Dealer's visible card
        dealer_hole_card: Dealer's hole card (known for peek logic)
        actions: List of action strings ("HIT", "STAND", "DOUBLE", "SPLIT", "SURRENDER")
                 consumed in order as decisions are made. Either actions or action_provider
                 must be provided, not both.
        bet_units: Initial bet amount
        rules: RulesPreset with rule configuration
        draw_fn: Optional function to draw cards (defaults to draw_card())
        action_provider: Optional callback Callable[[HandState], Action] that provides
                        actions on demand. If provided, actions parameter is ignored.
    
    Returns:
        List[ResolvedHand] - one per final subhand, in order resolved
    
    Raises:
        ValueError: If an illegal action is attempted, or if neither actions nor
                   action_provider is provided
        RuntimeError: If action sequence is exhausted before round completes
    """
    if actions is None and action_provider is None:
        raise ValueError("Either actions or action_provider must be provided")
    
    if actions is not None and action_provider is not None:
        raise ValueError("Cannot provide both actions and action_provider")
    if draw_fn is None:
        draw_fn = draw_card
    
    # Initialize round
    round_id = str(uuid.uuid4())
    action_idx = 0
    resolved_hands_data: List[dict] = []  # Store hand data before creating ResolvedHand objects
    
    # Determine if dealer has blackjack (for early/late surrender logic)
    dealer_checked_blackjack = False
    if rules.dealer_peeks_for_blackjack:
        dealer_value, _ = hand_value([dealer_upcard, dealer_hole_card])
        dealer_checked_blackjack = dealer_value == 21
    
    # Queue of pending hands to process
    # Each entry: (cards, bet, is_split_hand, split_depth)
    pending_hands: List[Tuple[List[str], float, bool, int]] = [
        (initial_player_cards.copy(), bet_units, False, 0)
    ]
    
    # Process each pending hand
    while pending_hands:
        player_cards, current_bet, is_split_hand, split_depth = pending_hands.pop(0)
        
        # Play this hand until it terminates
        final_action = None
        
        while True:
            # Build current state
            state = HandState(
                player_cards=player_cards,
                dealer_upcard=dealer_upcard,
                is_split_hand=is_split_hand,
                split_depth=split_depth,
                num_split_hands_existing=len(pending_hands) + len(resolved_hands_data) + 1,
                dealer_checked_blackjack=dealer_checked_blackjack,
            )
            
            # Compute legal actions
            legal_actions = allowed_actions(rules, state)
            
            # Get next action from tape or provider
            if action_provider is not None:
                # Use callback to get action
                action = action_provider(state)
                action_str = action.name
            else:
                # Use action tape
                if action_idx >= len(actions):
                    raise RuntimeError(
                        f"Action sequence exhausted. Expected more actions for hand "
                        f"with cards {player_cards}"
                    )
                
                action_str = actions[action_idx]
                action_idx += 1
                
                # Convert string to Action enum
                try:
                    action = Action[action_str]
                except KeyError:
                    raise ValueError(f"Unknown action: {action_str}")
            
            if action not in legal_actions:
                raise ValueError(
                    f"Illegal action {action_str} for state {state}. "
                    f"Legal actions: {legal_actions}"
                )
            
            final_action = action_str
            
            # Apply action
            if action == Action.HIT:
                player_cards.append(draw_fn())
                # Check for bust
                value, _ = hand_value(player_cards)
                if value > 21:
                    final_action = "BUST"
                    break
                # Continue to next decision
                continue
            
            elif action == Action.STAND:
                break
            
            elif action == Action.DOUBLE:
                current_bet *= 2
                player_cards.append(draw_fn())
                break
            
            elif action == Action.SURRENDER:
                # Surrender ends immediately
                break
            
            elif action == Action.SPLIT:
                # Validate it's a pair (using normalized ranks for 10-value cards)
                if len(player_cards) != 2:
                    raise ValueError(f"Cannot split: need exactly 2 cards, got {len(player_cards)}")
                
                # Normalize ranks for comparison (T/J/Q/K all normalize to "10")
                from rules import _norm_rank
                if _norm_rank(player_cards[0]) != _norm_rank(player_cards[1]):
                    raise ValueError(f"Cannot split non-pair: {player_cards}")
                
                # Create two new hands
                left_card = player_cards[0]
                right_card = player_cards[1]
                
                # Draw one card to each new hand
                left_hand = [left_card, draw_fn()]
                right_hand = [right_card, draw_fn()]
                
                # Add to pending queue (left first, then right)
                pending_hands.insert(0, (right_hand, current_bet, True, split_depth + 1))
                pending_hands.insert(0, (left_hand, current_bet, True, split_depth + 1))
                
                # This hand is done (split into two)
                break
        
        # Resolve this hand (unless it was a split)
        if final_action != "SPLIT":
            # Settle the hand
            if final_action == "SURRENDER":
                outcome = "SURRENDER"
                net = -0.5 * current_bet
            else:
                outcome_enum, net = settle_hand(
                    player_cards,
                    dealer_upcard,
                    dealer_hole_card,
                    final_action,
                    current_bet,
                    rules,
                )
                outcome = outcome_enum.value
            
            # Store hand data (split_index will be set later)
            hand_id = str(uuid.uuid4())
            resolved_hands_data.append({
                'round_id': round_id,
                'hand_id': hand_id,
                'split_index': len(resolved_hands_data),  # Will be correct since we process in order
                'total_split_hands': 0,  # Will be set after all hands resolved
                'player_cards': player_cards,
                'final_action': final_action,
                'outcome': outcome,
                'net_units': net,
                'bet_units': current_bet,
                'is_split_hand': is_split_hand,
                'split_depth': split_depth,
            })
    
    # Now create ResolvedHand objects with correct total_split_hands
    total = len(resolved_hands_data)
    resolved_hands = []
    for hand_data in resolved_hands_data:
        hand_data['total_split_hands'] = total
        resolved_hands.append(ResolvedHand(**hand_data))
    
    return resolved_hands
