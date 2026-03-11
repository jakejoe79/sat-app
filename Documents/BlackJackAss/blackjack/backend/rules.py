"""Rule presets for Phase 1 Blackjack Engine"""
from dataclasses import dataclass, asdict
from enum import Enum, auto
from typing import Dict, List, Any, Tuple, FrozenSet


class ShoeModel(str, Enum):
    """Shoe composition model for EV/advice calculations"""
    INFINITE = "infinite"  # CSM-like; infinite deck probabilities
    FINITE = "finite"      # Finite shoe with penetration tracking


class SurrenderType(str, Enum):
    """Surrender availability"""
    NONE = "none"
    LATE = "late"
    EARLY = "early"


class Action(Enum):
    """Player actions in blackjack"""
    HIT = auto()
    STAND = auto()
    DOUBLE = auto()
    SPLIT = auto()
    SURRENDER = auto()


@dataclass(frozen=True, slots=True)
class HandState:
    """
    Immutable representation of a hand's current state.
    
    Used as input to action-gating helpers (can_double, can_split, can_surrender).
    Keeps helpers pure and easy to unit test.
    """
    player_cards: List[str]  # e.g., ["8", "8"]
    dealer_upcard: str  # e.g., "6"
    is_split_hand: bool = False  # True if this hand came from a split
    split_depth: int = 0  # 0=original, 1=post-split, 2=post-resplit, etc.
    num_split_hands_existing: int = 1  # How many hands currently exist in the round
    dealer_checked_blackjack: bool = False  # Whether dealer peek/check already happened


@dataclass(frozen=True, slots=True)
class RulesPreset:
    """
    Immutable rule configuration for a specific table variant.
    
    Frozen + slots for hashability (safe for caching) and memory efficiency.
    
    Payout semantics:
    - Regular win: +1 unit
    - Regular loss: -1 unit
    - Push: 0 units
    - Blackjack win: +blackjack_payout units (e.g., +1.5 for 3:2, +1.2 for 6:5)
    - Surrender: -0.5 units
    """
    rules_id: str
    num_decks: int
    dealer_hits_soft_17: bool
    double_after_split: bool
    blackjack_payout: float  # Profit units on BJ (1.5 for 3:2, 1.2 for 6:5)
    
    # Phase 1 defaults
    shoe_model: ShoeModel = ShoeModel.INFINITE
    surrender_type: SurrenderType = SurrenderType.LATE
    
    # Phase 2: DOUBLE constraints
    double_any_two: bool = True
    double_allowed_totals: Tuple[int, ...] = (9, 10, 11)  # Used only if double_any_two=False
    
    # Phase 2: SPLIT constraints
    max_split_hands: int = 4
    resplit_aces: bool = False
    hit_split_aces: bool = False
    allow_resplit_non_aces: bool = True
    
    # Phase 2: SURRENDER + edge cases
    dealer_peeks_for_blackjack: bool = True
    blackjack_pays_3to2_after_split: bool = False
    
    def __str__(self) -> str:
        return self.rules_id
    
    @property
    def surrender_allowed(self) -> bool:
        """Convenience property: check if surrender is available"""
        return self.surrender_type != SurrenderType.NONE
    
    def to_dict(self) -> dict:
        """
        Serialize to dict for FastAPI/Pydantic.
        
        Enums are converted to their string values.
        """
        d = asdict(self)
        d["shoe_model"] = self.shoe_model.value
        d["surrender_type"] = self.surrender_type.value
        return d


# Phase 1: 4 presets covering online-casino realistic scenarios
RULES_PRESETS: Dict[str, RulesPreset] = {
    "8D_H17_DAS_LS_3to2": RulesPreset(
        rules_id="8D_H17_DAS_LS_3to2",
        num_decks=8,
        dealer_hits_soft_17=True,
        double_after_split=True,
        blackjack_payout=1.5,
        surrender_type=SurrenderType.LATE,
    ),
    "6D_H17_DAS_noLS_3to2": RulesPreset(
        rules_id="6D_H17_DAS_noLS_3to2",
        num_decks=6,
        dealer_hits_soft_17=True,
        double_after_split=True,
        blackjack_payout=1.5,
        surrender_type=SurrenderType.NONE,
    ),
    "6D_S17_DAS_LS_3to2": RulesPreset(
        rules_id="6D_S17_DAS_LS_3to2",
        num_decks=6,
        dealer_hits_soft_17=False,
        double_after_split=True,
        blackjack_payout=1.5,
        surrender_type=SurrenderType.LATE,
    ),
    "6D_H17_DAS_noLS_6to5": RulesPreset(
        rules_id="6D_H17_DAS_noLS_6to5",
        num_decks=6,
        dealer_hits_soft_17=True,
        double_after_split=True,
        blackjack_payout=1.2,
        surrender_type=SurrenderType.NONE,
    ),
}


def get_rules(rules_id: str) -> RulesPreset:
    """
    Get a rule preset by ID.
    
    Args:
        rules_id: Rule preset identifier
    
    Returns:
        RulesPreset (frozen, hashable)
    
    Raises:
        ValueError: If rules_id not found
    """
    if rules_id not in RULES_PRESETS:
        raise ValueError(
            f"Unknown rules_id: {rules_id}. "
            f"Available: {list(RULES_PRESETS.keys())}"
        )
    return RULES_PRESETS[rules_id]


def list_rules() -> List[str]:
    """
    List all available rule preset IDs.
    
    Returns:
        List of rule preset IDs
    """
    return list(RULES_PRESETS.keys())


def list_rule_presets() -> List[RulesPreset]:
    """
    List all available rule presets (full objects).
    
    Useful for frontend dropdowns and API responses.
    
    Returns:
        List of RulesPreset objects
    """
    return list(RULES_PRESETS.values())


# ============================================================================
# Phase 2: Helper Functions for Action Gating
# ============================================================================

def _norm_rank(c: str) -> str:
    """
    Normalize card rank for pair matching.
    
    Treats T/J/Q/K as "10" for split rules.
    """
    return "10" if c in "TJQK" else c


def can_double(rules: RulesPreset, state: HandState) -> bool:
    """
    Determine if doubling is allowed in current state.
    
    Args:
        rules: RulesPreset with rule configuration
        state: HandState with current hand information
    
    Returns:
        True if double is allowed, False otherwise
    
    Rules:
    - Must have exactly 2 cards to double
    - If split hand: requires rules.double_after_split=True
    - If double_any_two=False: only allow on specific totals (9, 10, 11)
    """
    # Must have exactly 2 cards to double
    if len(state.player_cards) != 2:
        return False
    
    # If this is a split hand, check DAS
    if state.is_split_hand and not rules.double_after_split:
        return False
    
    # If double_any_two=False, only allow on specific totals
    if not rules.double_any_two:
        try:
            from .engine import hand_value
        except ImportError:
            from engine import hand_value
        
        total, _ = hand_value(state.player_cards)
        if total not in rules.double_allowed_totals:
            return False
    
    return True


def can_split(rules: RulesPreset, state: HandState) -> bool:
    """
    Determine if splitting is allowed in current state.
    
    Args:
        rules: RulesPreset with rule configuration
        state: HandState with current hand information
    
    Returns:
        True if split is allowed, False otherwise
    
    Rules:
    - Must have exactly 2 cards of same rank (normalized)
    - Cannot exceed max_split_hands
    - Cannot resplit aces if resplit_aces=False
    - Cannot resplit non-aces if allow_resplit_non_aces=False
    - Face cards (T, J, Q, K) normalize to 10-value
    """
    cards = state.player_cards
    
    # Must have exactly 2 cards
    if len(cards) != 2:
        return False
    
    # Cards must be same rank (normalize face cards to 10)
    if _norm_rank(cards[0]) != _norm_rank(cards[1]):
        return False
    
    # Check max split hands limit
    # num_split_hands_existing is the current count of hands
    # If we split, we'll have num_split_hands_existing + 1 hands
    if state.num_split_hands_existing >= rules.max_split_hands:
        return False
    
    # If this is a resplit (split_depth > 0), apply resplit rules
    rank = _norm_rank(cards[0])
    if state.split_depth > 0:
        if rank == "A":
            return rules.resplit_aces
        return rules.allow_resplit_non_aces
    
    # Initial split allowed
    return True


def can_surrender(rules: RulesPreset, state: HandState) -> bool:
    """
    Determine if surrender is allowed in current state.
    
    Args:
        rules: RulesPreset with rule configuration
        state: HandState with current hand information
    
    Returns:
        True if surrender is allowed, False otherwise
    
    Rules:
    - Surrender must be enabled (surrender_type != NONE)
    - Early surrender only if surrender_type == EARLY and dealer hasn't checked yet
    - Late surrender allowed if surrender_type == LATE and dealer has checked
    - If surrender_type == EARLY, only allowed before dealer checks
    - If dealer doesn't peek, only late surrender is meaningful
    """
    # Usually surrender is only on the initial 2-card hand
    if len(state.player_cards) != 2:
        return False
    
    # Surrender must be enabled
    if rules.surrender_type == SurrenderType.NONE:
        return False
    
    # Determine early vs late based on dealer peek and check status
    if rules.dealer_peeks_for_blackjack:
        # Dealer peeks; distinguish early vs late
        if state.dealer_checked_blackjack:
            # Dealer has checked; only late surrender allowed
            return rules.surrender_type == SurrenderType.LATE
        else:
            # Dealer hasn't checked yet; early surrender allowed if enabled
            return rules.surrender_type == SurrenderType.EARLY
    else:
        # Dealer doesn't peek; only late surrender is meaningful
        return rules.surrender_type in (SurrenderType.LATE, SurrenderType.EARLY)


def allowed_actions(rules: RulesPreset, state: HandState) -> FrozenSet[Action]:
    """
    Compute legal actions for current state.
    
    Single source of truth for action legality. Returns frozenset so it's
    hashable and immutable (safe for caching).
    
    Args:
        rules: RulesPreset with rule configuration
        state: HandState with current hand information
    
    Returns:
        frozenset of Action enum values that are legal in this state
    
    Always includes HIT and STAND. Conditionally includes DOUBLE, SPLIT, SURRENDER
    based on rules and state.
    """
    actions: set[Action] = {Action.HIT, Action.STAND}
    
    if can_double(rules, state):
        actions.add(Action.DOUBLE)
    if can_split(rules, state):
        actions.add(Action.SPLIT)
    if can_surrender(rules, state):
        actions.add(Action.SURRENDER)
    
    return frozenset(actions)
