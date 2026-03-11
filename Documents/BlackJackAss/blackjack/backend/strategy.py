"""Basic Strategy Tables for Phase 1 Blackjack Engine"""
from typing import Dict, Optional, FrozenSet
from rules import RulesPreset, Action


# Fallback priority for action selection when preferred action is illegal
FALLBACK_PRIORITY: tuple[Action, ...] = (
    Action.SPLIT,
    Action.DOUBLE,
    Action.HIT,
    Action.STAND,
    Action.SURRENDER,
)


class StrategyTable:
    """
    Basic strategy lookup table for a specific rule preset.
    
    Supports:
    - Hard hands (HARD_5 through HARD_20)
    - Soft hands (SOFT_13 through SOFT_20)
    - Pairs (PAIR_2 through PAIR_A)
    
    Actions: HIT, STAND, DOUBLE, SPLIT, SURRENDER
    """
    
    def __init__(self, rules: RulesPreset):
        self.rules = rules
        self.table = self._build_table()
    
    def _build_table(self) -> Dict[str, Dict[str, str]]:
        """
        Build strategy table as nested dict:
        table[player_key][dealer_upcard] = action
        
        This is a simplified H17/S17 basic strategy.
        For production, use verified tables from gambling literature.
        """
        table = {}
        
        # Hard hands
        hard_hands = {
            "HARD_5": {"2": "HIT", "3": "HIT", "4": "HIT", "5": "HIT", "6": "HIT", "7": "HIT", "8": "HIT", "9": "HIT", "10": "HIT", "A": "HIT"},
            "HARD_6": {"2": "HIT", "3": "HIT", "4": "HIT", "5": "HIT", "6": "HIT", "7": "HIT", "8": "HIT", "9": "HIT", "10": "HIT", "A": "HIT"},
            "HARD_7": {"2": "HIT", "3": "HIT", "4": "HIT", "5": "HIT", "6": "HIT", "7": "HIT", "8": "HIT", "9": "HIT", "10": "HIT", "A": "HIT"},
            "HARD_8": {"2": "HIT", "3": "HIT", "4": "HIT", "5": "HIT", "6": "HIT", "7": "HIT", "8": "HIT", "9": "HIT", "10": "HIT", "A": "HIT"},
            "HARD_9": {"2": "HIT", "3": "DOUBLE", "4": "DOUBLE", "5": "DOUBLE", "6": "DOUBLE", "7": "HIT", "8": "HIT", "9": "HIT", "10": "HIT", "A": "HIT"},
            "HARD_10": {"2": "DOUBLE", "3": "DOUBLE", "4": "DOUBLE", "5": "DOUBLE", "6": "DOUBLE", "7": "DOUBLE", "8": "DOUBLE", "9": "DOUBLE", "10": "HIT", "A": "HIT"},
            "HARD_11": {"2": "DOUBLE", "3": "DOUBLE", "4": "DOUBLE", "5": "DOUBLE", "6": "DOUBLE", "7": "DOUBLE", "8": "DOUBLE", "9": "DOUBLE", "10": "DOUBLE", "A": "DOUBLE"},
            "HARD_12": {"2": "HIT", "3": "HIT", "4": "STAND", "5": "STAND", "6": "STAND", "7": "HIT", "8": "HIT", "9": "HIT", "10": "HIT", "A": "HIT"},
            "HARD_13": {"2": "STAND", "3": "STAND", "4": "STAND", "5": "STAND", "6": "STAND", "7": "HIT", "8": "HIT", "9": "HIT", "10": "HIT", "A": "HIT"},
            "HARD_14": {"2": "STAND", "3": "STAND", "4": "STAND", "5": "STAND", "6": "STAND", "7": "HIT", "8": "HIT", "9": "HIT", "10": "HIT", "A": "HIT"},
            "HARD_15": {"2": "STAND", "3": "STAND", "4": "STAND", "5": "STAND", "6": "STAND", "7": "HIT", "8": "HIT", "9": "HIT", "10": "HIT", "A": "HIT"},
            "HARD_16": {"2": "STAND", "3": "STAND", "4": "STAND", "5": "STAND", "6": "STAND", "7": "HIT", "8": "HIT", "9": "HIT", "10": "HIT", "A": "HIT"},
            "HARD_17": {"2": "STAND", "3": "STAND", "4": "STAND", "5": "STAND", "6": "STAND", "7": "STAND", "8": "STAND", "9": "STAND", "10": "STAND", "A": "STAND"},
            "HARD_18": {"2": "STAND", "3": "STAND", "4": "STAND", "5": "STAND", "6": "STAND", "7": "STAND", "8": "STAND", "9": "STAND", "10": "STAND", "A": "STAND"},
            "HARD_19": {"2": "STAND", "3": "STAND", "4": "STAND", "5": "STAND", "6": "STAND", "7": "STAND", "8": "STAND", "9": "STAND", "10": "STAND", "A": "STAND"},
            "HARD_20": {"2": "STAND", "3": "STAND", "4": "STAND", "5": "STAND", "6": "STAND", "7": "STAND", "8": "STAND", "9": "STAND", "10": "STAND", "A": "STAND"},
        }
        
        # Soft hands
        soft_hands = {
            "SOFT_13": {"2": "HIT", "3": "HIT", "4": "HIT", "5": "DOUBLE", "6": "DOUBLE", "7": "HIT", "8": "HIT", "9": "HIT", "10": "HIT", "A": "HIT"},
            "SOFT_14": {"2": "HIT", "3": "HIT", "4": "HIT", "5": "DOUBLE", "6": "DOUBLE", "7": "HIT", "8": "HIT", "9": "HIT", "10": "HIT", "A": "HIT"},
            "SOFT_15": {"2": "HIT", "3": "HIT", "4": "DOUBLE", "5": "DOUBLE", "6": "DOUBLE", "7": "HIT", "8": "HIT", "9": "HIT", "10": "HIT", "A": "HIT"},
            "SOFT_16": {"2": "HIT", "3": "HIT", "4": "DOUBLE", "5": "DOUBLE", "6": "DOUBLE", "7": "HIT", "8": "HIT", "9": "HIT", "10": "HIT", "A": "HIT"},
            "SOFT_17": {"2": "HIT", "3": "DOUBLE", "4": "DOUBLE", "5": "DOUBLE", "6": "DOUBLE", "7": "HIT", "8": "HIT", "9": "HIT", "10": "HIT", "A": "HIT"},
            "SOFT_18": {"2": "STAND", "3": "DOUBLE", "4": "DOUBLE", "5": "DOUBLE", "6": "DOUBLE", "7": "STAND", "8": "STAND", "9": "HIT", "10": "HIT", "A": "STAND"},
            "SOFT_19": {"2": "STAND", "3": "STAND", "4": "STAND", "5": "STAND", "6": "STAND", "7": "STAND", "8": "STAND", "9": "STAND", "10": "STAND", "A": "STAND"},
            "SOFT_20": {"2": "STAND", "3": "STAND", "4": "STAND", "5": "STAND", "6": "STAND", "7": "STAND", "8": "STAND", "9": "STAND", "10": "STAND", "A": "STAND"},
        }
        
        # Pairs
        pairs = {
            "PAIR_2": {"2": "SPLIT", "3": "SPLIT", "4": "SPLIT", "5": "SPLIT", "6": "SPLIT", "7": "SPLIT", "8": "HIT", "9": "HIT", "10": "HIT", "A": "HIT"},
            "PAIR_3": {"2": "SPLIT", "3": "SPLIT", "4": "SPLIT", "5": "SPLIT", "6": "SPLIT", "7": "SPLIT", "8": "HIT", "9": "HIT", "10": "HIT", "A": "HIT"},
            "PAIR_4": {"2": "HIT", "3": "HIT", "4": "HIT", "5": "SPLIT", "6": "SPLIT", "7": "HIT", "8": "HIT", "9": "HIT", "10": "HIT", "A": "HIT"},
            "PAIR_5": {"2": "DOUBLE", "3": "DOUBLE", "4": "DOUBLE", "5": "DOUBLE", "6": "DOUBLE", "7": "DOUBLE", "8": "DOUBLE", "9": "DOUBLE", "10": "HIT", "A": "HIT"},
            "PAIR_6": {"2": "SPLIT", "3": "SPLIT", "4": "SPLIT", "5": "SPLIT", "6": "SPLIT", "7": "HIT", "8": "HIT", "9": "HIT", "10": "HIT", "A": "HIT"},
            "PAIR_7": {"2": "SPLIT", "3": "SPLIT", "4": "SPLIT", "5": "SPLIT", "6": "SPLIT", "7": "SPLIT", "8": "HIT", "9": "HIT", "10": "HIT", "A": "HIT"},
            "PAIR_8": {"2": "SPLIT", "3": "SPLIT", "4": "SPLIT", "5": "SPLIT", "6": "SPLIT", "7": "SPLIT", "8": "SPLIT", "9": "SPLIT", "10": "SPLIT", "A": "SPLIT"},
            "PAIR_9": {"2": "SPLIT", "3": "SPLIT", "4": "SPLIT", "5": "SPLIT", "6": "SPLIT", "7": "STAND", "8": "SPLIT", "9": "SPLIT", "10": "STAND", "A": "STAND"},
            "PAIR_10": {"2": "STAND", "3": "STAND", "4": "STAND", "5": "STAND", "6": "STAND", "7": "STAND", "8": "STAND", "9": "STAND", "10": "STAND", "A": "STAND"},
            "PAIR_A": {"2": "SPLIT", "3": "SPLIT", "4": "SPLIT", "5": "SPLIT", "6": "SPLIT", "7": "SPLIT", "8": "SPLIT", "9": "SPLIT", "10": "SPLIT", "A": "SPLIT"},
        }
        
        table.update(hard_hands)
        table.update(soft_hands)
        table.update(pairs)
        
        return table
    
    def get_action(self, player_key: str, dealer_upcard: str) -> Optional[str]:
        """
        Look up recommended action for a player hand vs dealer upcard.
        
        Args:
            player_key: e.g., "HARD_12", "SOFT_18", "PAIR_8"
            dealer_upcard: "2"-"A"
        
        Returns:
            Action string: "HIT", "STAND", "DOUBLE", "SPLIT", or None if not found
        """
        if player_key not in self.table:
            return None
        
        if dealer_upcard not in self.table[player_key]:
            return None
        
        return self.table[player_key][dealer_upcard]
    
    def get_action_with_gating(
        self, player_key: str, dealer_upcard: str, allowed: FrozenSet[Action]
    ) -> Action:
        """
        Look up recommended action and apply fallback if illegal.
        
        This is the Phase 2 entry point: strategy never re-checks legality.
        If the preferred action isn't in allowed_actions, fall back deterministically.
        
        Args:
            player_key: e.g., "HARD_12", "SOFT_18", "PAIR_8"
            dealer_upcard: "2"-"A"
            allowed: frozenset of legal actions from allowed_actions(rules, state)
        
        Returns:
            Action enum value that is guaranteed to be in allowed
        
        Raises:
            RuntimeError: If no legal action can be found (should be unreachable
                         since HIT/STAND are always legal)
        """
        # Look up preferred action from table
        preferred_str = self.get_action(player_key, dealer_upcard)
        
        # Convert string to Action enum
        if preferred_str:
            try:
                preferred = Action[preferred_str]
            except KeyError:
                preferred = None
        else:
            preferred = None
        
        # If preferred action is legal, use it
        if preferred and preferred in allowed:
            return preferred
        
        # Otherwise, fall back to first legal action in priority order
        for action in FALLBACK_PRIORITY:
            if action in allowed:
                return action
        
        # Should be unreachable since HIT/STAND are always legal
        raise RuntimeError(
            f"No legal actions available for player_key={player_key}, "
            f"upcard={dealer_upcard}, allowed={allowed}"
        )


def get_strategy_table(rules: RulesPreset) -> StrategyTable:
    """Get strategy table for a specific rule preset"""
    return StrategyTable(rules)
