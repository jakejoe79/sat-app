"""
Phase 2 Simulator: Generates rounds with splits/doubles/surrenders
"""
import time
import uuid
from typing import List, Generator, Optional
from engine import (
    resolve_round, ResolvedHand, hand_value, player_key, draw_card
)
from rules import (
    RulesPreset, get_rules, HandState, allowed_actions, Action
)
from strategy import get_strategy_table
from models import HandResolvedEvent, ActionEnum, OutcomeEnum, SourceEnum


class RoundSimulator:
    """
    Generates bulk rounds using basic strategy policy.
    
    Each round can produce N resolved hands (N >= 1 for splits).
    Yields HandResolvedEvent objects for ingestion into stats aggregator.
    """
    
    def __init__(self, rules: RulesPreset):
        self.rules = rules
        self.strategy = get_strategy_table(rules)
    
    def _action_provider(self, state: HandState) -> Action:
        """
        Callback for resolve_round() to provide actions on demand.
        
        Uses strategy table with action gating.
        """
        # Compute legal actions
        legal_actions = allowed_actions(self.rules, state)
        
        # Get player key for strategy lookup
        # For hands with > 2 cards, use the first 2 cards for strategy lookup
        # (strategy table is based on initial 2-card hands)
        lookup_cards = state.player_cards[:2]
        pkey = player_key(lookup_cards)
        
        # Get action from strategy with gating
        action = self.strategy.get_action_with_gating(
            pkey, state.dealer_upcard, legal_actions
        )
        
        return action
    
    def generate_round(
        self, ts: int, casino_label: Optional[str] = None
    ) -> List[HandResolvedEvent]:
        """
        Generate a single round (may produce multiple hands if split).
        
        Returns:
            List[HandResolvedEvent] - one per resolved subhand
        
        Contract (Phase 2 invariants):
        - Exactly one event has splitIndex==0 per round
        - totalSplitHands == len(events) for that round
        - All events in a round share the same roundId
        """
        # Deal initial cards
        player_cards = [draw_card(), draw_card()]
        dealer_upcard = draw_card()
        dealer_hole = draw_card()
        
        # Resolve round using engine with action provider
        resolved_hands = resolve_round(
            initial_player_cards=player_cards,
            dealer_upcard=dealer_upcard,
            dealer_hole_card=dealer_hole,
            bet_units=1.0,
            rules=self.rules,
            draw_fn=draw_card,
            action_provider=self._action_provider,
        )
        
        # Convert each ResolvedHand to HandResolvedEvent
        events = []
        for resolved_hand in resolved_hands:
            # Determine if this round had a split
            is_split_round = resolved_hand.total_split_hands > 1
            
            # Set origin fields only on splitIndex == 0
            if is_split_round and resolved_hand.split_index == 0:
                origin_player_key = player_key(player_cards)
                origin_decision = ActionEnum.SPLIT
            else:
                origin_player_key = None
                origin_decision = None
            
            # Get player key for this specific hand (after split context)
            # Use first 2 cards for strategy lookup (strategy table is 2-card based)
            lookup_cards = resolved_hand.player_cards[:2]
            pkey = player_key(lookup_cards)
            
            # Map outcome string to enum
            outcome_map = {
                "WIN": OutcomeEnum.WIN,
                "LOSS": OutcomeEnum.LOSS,
                "PUSH": OutcomeEnum.PUSH,
                "BJ": OutcomeEnum.BJ,
                "SURRENDER": OutcomeEnum.LOSS,  # Surrender is a loss
            }
            outcome = outcome_map.get(resolved_hand.outcome, OutcomeEnum.LOSS)
            
            # Calculate dealer total
            dealer_cards = [dealer_upcard, dealer_hole]
            dealer_value, _ = hand_value(dealer_cards)
            
            # Calculate player total
            player_value, _ = hand_value(resolved_hand.player_cards)
            
            # Create event
            event = HandResolvedEvent(
                ts=ts,
                rulesId=self.rules.rules_id,
                playerKey=pkey,
                dealerUpcard=dealer_upcard,
                userAction=ActionEnum(resolved_hand.final_action if resolved_hand.final_action != "BUST" else "HIT"),
                outcome=outcome,
                netUnits=resolved_hand.net_units,
                betUnits=resolved_hand.bet_units,
                casinoLabel=casino_label,
                source=SourceEnum.SIM,
                playerTotal=player_value,
                dealerTotal=dealer_value,
                playerBusted=player_value > 21,
                dealerBusted=dealer_value > 21,
                # Phase 2 fields
                roundId=resolved_hand.round_id,
                handId=resolved_hand.hand_id,
                splitIndex=resolved_hand.split_index,
                totalSplitHands=resolved_hand.total_split_hands,
                originPlayerKey=origin_player_key,
                originDecision=origin_decision,
            )
            events.append(event)
        
        # Contract assertions (Phase 2 invariants)
        # Exactly one event has splitIndex==0 per round
        split_index_0_count = sum(1 for e in events if e.splitIndex == 0)
        assert split_index_0_count == 1, (
            f"Contract violation: expected exactly 1 event with splitIndex==0, "
            f"got {split_index_0_count}. Events: {[(e.splitIndex, e.totalSplitHands) for e in events]}"
        )
        
        # totalSplitHands == len(events) for that round
        if events:
            total_split_hands = events[0].totalSplitHands
            assert total_split_hands == len(events), (
                f"Contract violation: totalSplitHands={total_split_hands} but got {len(events)} events"
            )
        
        # All events in a round share the same roundId
        if events:
            round_id = events[0].roundId
            for e in events:
                assert e.roundId == round_id, (
                    f"Contract violation: events have different roundIds: {round_id} vs {e.roundId}"
                )
        
        return events
    
    def generate_rounds(
        self, num_rounds: int, casino_label: Optional[str] = None
    ) -> Generator[List[HandResolvedEvent], None, None]:
        """
        Generate multiple rounds.
        
        Yields:
            List[HandResolvedEvent] - events from each round
        """
        for i in range(num_rounds):
            ts = int(time.time() * 1000) + i  # Millisecond timestamps
            yield self.generate_round(ts, casino_label)


def simulate_rounds(
    rules_id: str,
    num_rounds: int,
    casino_label: Optional[str] = None,
) -> Generator[List[HandResolvedEvent], None, None]:
    """
    Convenience function to simulate rounds.
    
    Args:
        rules_id: Rule preset ID
        num_rounds: Number of rounds to generate
        casino_label: Optional casino label for tracking
    
    Yields:
        List[HandResolvedEvent] - events from each round
    """
    rules = get_rules(rules_id)
    sim = RoundSimulator(rules)
    yield from sim.generate_rounds(num_rounds, casino_label)
