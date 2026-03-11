"""Bulk Hand Simulator for Phase 1 Blackjack Engine"""
import random
from typing import List, Dict, Generator
from engine import hand_value, settle_hand, player_key, draw_card
from rules import RulesPreset, get_rules
from strategy import get_strategy_table
from models import HandResolvedEvent, OutcomeEnum, ActionEnum


class HandSimulator:
    """
    Generates bulk hands using basic strategy policy.
    
    Yields HandResolvedEvent objects for ingestion into stats aggregator.
    """
    
    def __init__(self, rules: RulesPreset):
        self.rules = rules
        self.strategy = get_strategy_table(rules)
    
    def generate_hand(self, ts: int, casino_label: str = None) -> HandResolvedEvent:
        """
        Generate a single hand using basic strategy.
        
        Returns:
            HandResolvedEvent ready for ingestion
        """
        # Deal initial cards
        player_cards = [draw_card(), draw_card()]
        dealer_upcard = draw_card()
        dealer_hole = draw_card()
        
        # Get player key and recommended action
        pkey = player_key(player_cards)
        recommended_action = self.strategy.get_action(pkey, dealer_upcard)
        
        if recommended_action is None:
            recommended_action = "STAND"
        
        # For now, player follows strategy (no mistakes)
        user_action = recommended_action
        
        # Resolve hand
        outcome, net_units = settle_hand(
            player_cards,
            dealer_upcard,
            dealer_hole,
            user_action,
            bet_units=1.0,
            rules=self.rules
        )
        
        # Map outcome to enum
        outcome_map = {
            "WIN": OutcomeEnum.WIN,
            "LOSS": OutcomeEnum.LOSS,
            "PUSH": OutcomeEnum.PUSH,
            "BJ": OutcomeEnum.BJ,
        }
        
        # Get final dealer value
        dealer_cards = [dealer_upcard, dealer_hole]
        dealer_value, _ = hand_value(dealer_cards)
        
        player_value, _ = hand_value(player_cards)
        
        return HandResolvedEvent(
            ts=ts,
            rulesId=self.rules.rules_id,
            playerKey=pkey,
            dealerUpcard=dealer_upcard,
            userAction=ActionEnum(user_action),
            recommendedAction=ActionEnum(recommended_action),
            outcome=outcome_map[outcome.value],
            netUnits=net_units,
            betUnits=1.0,
            casinoLabel=casino_label,
            source="sim",
            playerTotal=player_value,
            dealerTotal=dealer_value,
            playerBusted=player_value > 21,
            dealerBusted=dealer_value > 21,
        )
    
    def generate_hands(self, num_hands: int, casino_label: str = None) -> Generator[HandResolvedEvent, None, None]:
        """
        Generate multiple hands.
        
        Yields:
            HandResolvedEvent objects
        """
        import time
        
        for i in range(num_hands):
            ts = int(time.time() * 1000) + i  # Millisecond timestamps
            yield self.generate_hand(ts, casino_label)


def simulate_hands(
    rules_id: str,
    num_hands: int,
    casino_label: str = None
) -> Generator[HandResolvedEvent, None, None]:
    """
    Convenience function to simulate hands.
    
    Args:
        rules_id: Rule preset ID
        num_hands: Number of hands to generate
        casino_label: Optional casino label for tracking
    
    Yields:
        HandResolvedEvent objects
    """
    rules = get_rules(rules_id)
    sim = HandSimulator(rules)
    yield from sim.generate_hands(num_hands, casino_label)
