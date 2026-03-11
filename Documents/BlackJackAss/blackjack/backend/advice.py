"""Monte Carlo EV Calculator and Advice Engine for Phase 1"""
import random
from typing import Dict, Tuple, Optional
from functools import lru_cache
from engine import hand_value, settle_hand, HandOutcome
from rules import RulesPreset, get_rules
from strategy import get_strategy_table


class EVCalculator:
    """
    Monte Carlo EV calculator for blackjack hands.
    
    Caches results by (rules_id, player_cards, dealer_upcard, action) to avoid
    redundant simulations.
    """
    
    def __init__(self, rules: RulesPreset, num_trials: int = 10000):
        self.rules = rules
        self.num_trials = num_trials
        self.cache: Dict[str, float] = {}
    
    def _cache_key(self, player_cards: Tuple[str, ...], dealer_upcard: str, action: str) -> str:
        """
        Generate cache key for EV lookup.
        
        Uses rules_id (stable identifier) rather than object hash.
        Canonicalizes cards for better cache hit rate:
        - Normalize face cards to "10" (J/Q/K → 10)
        - Sort player cards for initial 2-card hands
        """
        # Normalize face cards to "10"
        normalized_cards = []
        for card in player_cards:
            if card in ["J", "Q", "K"]:
                normalized_cards.append("10")
            else:
                normalized_cards.append(card)
        
        # Sort for initial 2-card hands (better cache hit rate)
        if len(normalized_cards) == 2:
            normalized_cards = tuple(sorted(normalized_cards))
        else:
            normalized_cards = tuple(normalized_cards)
        
        return f"{self.rules.rules_id}|{normalized_cards}|{dealer_upcard}|{action}"
    
    def simulate_action(self, player_cards: list, dealer_upcard: str, action: str) -> float:
        """
        Simulate an action via Monte Carlo and return expected value.
        
        Args:
            player_cards: Player's current cards
            dealer_upcard: Dealer's upcard
            action: "HIT", "STAND", "DOUBLE"
        
        Returns:
            Expected value (in units) for this action
        """
        cache_key = self._cache_key(tuple(player_cards), dealer_upcard, action)
        
        if cache_key in self.cache:
            return self.cache[cache_key]
        
        total_ev = 0.0
        
        for _ in range(self.num_trials):
            # Simulate one trial
            trial_cards = player_cards.copy()
            
            # Apply action
            if action == "HIT":
                trial_cards.append(self._draw_card())
                player_val, _ = hand_value(trial_cards)
                
                # If bust, EV = -1
                if player_val > 21:
                    total_ev -= 1.0
                    continue
                
                # If not bust, dealer plays and settle
                dealer_hole = self._draw_card()
                outcome, net = settle_hand(trial_cards, dealer_upcard, dealer_hole, "HIT", 1.0, self.rules)
                total_ev += net
            
            elif action == "STAND":
                dealer_hole = self._draw_card()
                outcome, net = settle_hand(trial_cards, dealer_upcard, dealer_hole, "STAND", 1.0, self.rules)
                total_ev += net
            
            elif action == "DOUBLE":
                trial_cards.append(self._draw_card())
                player_val, _ = hand_value(trial_cards)
                
                if player_val > 21:
                    total_ev -= 2.0
                    continue
                
                dealer_hole = self._draw_card()
                outcome, net = settle_hand(trial_cards, dealer_upcard, dealer_hole, "DOUBLE", 2.0, self.rules)
                total_ev += net
        
        ev = total_ev / self.num_trials
        self.cache[cache_key] = ev
        return ev
    
    def _draw_card(self) -> str:
        """Draw random card from infinite deck"""
        cards = ['2', '3', '4', '5', '6', '7', '8', '9', '10', 'J', 'Q', 'K', 'A']
        return random.choice(cards)


class AdviceEngine:
    """
    Provides strategy recommendations and optional EV calculations.
    
    Uses basic strategy as primary policy, with optional Monte Carlo EV
    for detailed analysis.
    """
    
    def __init__(self, rules: RulesPreset, compute_ev: bool = False, num_trials: int = 10000):
        self.rules = rules
        self.strategy = get_strategy_table(rules)
        self.compute_ev = compute_ev
        self.ev_calc = EVCalculator(rules, num_trials) if compute_ev else None
    
    def get_advice(
        self,
        player_cards: list,
        dealer_upcard: str,
        can_double: bool = False,
        can_split: bool = False,
        can_surrender: bool = False
    ) -> Dict:
        """
        Get strategy recommendation for a hand.
        
        Phase 1: Only HIT and STAND are supported.
        can_double, can_split, can_surrender are reserved for Phase 2+.
        
        Args:
            player_cards: Player's current cards (list of strings)
            dealer_upcard: Dealer's upcard
            can_double: Whether doubling is allowed (Phase 2+)
            can_split: Whether splitting is allowed (Phase 2+)
            can_surrender: Whether surrender is allowed (Phase 2+)
        
        Returns:
            {
                "recommended_action": "HIT" | "STAND",
                "explanation": "...",
                "recommended_ev": 0.25 (optional, if compute_ev=True),
                "evs_by_action": {...} (optional, if compute_ev=True)
            }
        """
        from engine import player_key as get_player_key
        
        pkey = get_player_key(player_cards)
        action = self.strategy.get_action(pkey, dealer_upcard)
        
        if action is None:
            return {
                "recommended_action": "STAND",
                "explanation": f"Unknown hand: {pkey}",
                "recommended_ev": None
            }
        
        # Phase 1: Filter to HIT/STAND only
        # (DOUBLE, SPLIT, SURRENDER not yet supported)
        if action not in ["HIT", "STAND"]:
            action = "STAND"  # Conservative fallback
        
        result = {
            "recommended_action": action,
            "explanation": f"{pkey} vs {dealer_upcard}: {action}",
            "recommended_ev": None,
            "evs_by_action": None
        }
        
        # Compute EV if requested
        if self.compute_ev and self.ev_calc:
            result["recommended_ev"] = round(self.ev_calc.simulate_action(player_cards, dealer_upcard, action), 4)
            
            # Optional: compute EV for all legal actions (Phase 1: HIT/STAND only)
            evs = {}
            for act in ["HIT", "STAND"]:
                evs[act] = round(self.ev_calc.simulate_action(player_cards, dealer_upcard, act), 4)
            
            result["evs_by_action"] = evs
        
        return result


def get_advice(
    rules_id: str,
    player_cards: list,
    dealer_upcard: str,
    can_double: bool = False,
    can_split: bool = False,
    can_surrender: bool = False,
    compute_ev: bool = False,
    num_trials: int = 10000
) -> dict:
    """
    Convenience function to get advice for a hand.
    
    Phase 1: Only HIT and STAND are supported.
    can_double, can_split, can_surrender are reserved for Phase 2+.
    
    Args:
        rules_id: Rule preset ID
        player_cards: Player's cards
        dealer_upcard: Dealer's upcard
        can_double: Whether doubling is allowed (Phase 2+)
        can_split: Whether splitting is allowed (Phase 2+)
        can_surrender: Whether surrender is allowed (Phase 2+)
        compute_ev: Whether to compute Monte Carlo EV
        num_trials: Number of MC trials (if compute_ev=True)
    
    Returns:
        Dict with recommended_action, explanation, and optional EV
        {
            "recommended_action": "HIT" | "STAND",
            "explanation": "...",
            "recommended_ev": 0.25 (optional),
            "evs_by_action": {...} (optional)
        }
    """
    rules = get_rules(rules_id)
    engine = AdviceEngine(rules, compute_ev=compute_ev, num_trials=num_trials)
    return engine.get_advice(player_cards, dealer_upcard, can_double, can_split, can_surrender)
