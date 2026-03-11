"""
Tests for Phase 2 engine: resolve_round() with splits/doubles/surrenders
"""
import pytest
from engine import resolve_round, ResolvedHand, hand_value
from rules import RulesPreset, SurrenderType, Action


@pytest.fixture
def rules_das_ls():
    """Standard Las Vegas rules: DAS, LS, 3:2 BJ"""
    return RulesPreset(
        rules_id="test_das_ls",
        num_decks=6,
        dealer_hits_soft_17=True,
        double_after_split=True,
        blackjack_payout=1.5,
        surrender_type=SurrenderType.LATE,
        max_split_hands=4,
        resplit_aces=False,
        hit_split_aces=False,
        allow_resplit_non_aces=True,
        dealer_peeks_for_blackjack=True,
        blackjack_pays_3to2_after_split=False,
    )


@pytest.fixture
def fixed_draw_sequence():
    """Create a fixed draw sequence for deterministic tests"""
    cards = ["2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K", "A"]
    idx = [0]
    
    def draw():
        card = cards[idx[0] % len(cards)]
        idx[0] += 1
        return card
    
    return draw


class TestResolveRoundBasic:
    """Basic resolve_round() tests"""
    
    def test_simple_hit_stand(self, rules_das_ls, fixed_draw_sequence):
        """Simple hand: HIT then STAND"""
        hands = resolve_round(
            initial_player_cards=["10", "5"],
            dealer_upcard="6",
            dealer_hole_card="K",
            actions=["HIT", "STAND"],
            bet_units=1.0,
            rules=rules_das_ls,
            draw_fn=fixed_draw_sequence,
        )
        
        assert len(hands) == 1
        assert hands[0].final_action == "STAND"
        assert hands[0].split_index == 0
        assert hands[0].total_split_hands == 1
        assert hands[0].is_split_hand is False
        assert hands[0].split_depth == 0
    
    def test_bust(self, rules_das_ls, fixed_draw_sequence):
        """Hand that busts"""
        hands = resolve_round(
            initial_player_cards=["10", "9"],
            dealer_upcard="6",
            dealer_hole_card="K",
            actions=["HIT", "HIT"],  # First HIT draws 2, second HIT draws 3 (bust)
            bet_units=1.0,
            rules=rules_das_ls,
            draw_fn=fixed_draw_sequence,
        )
        
        assert len(hands) == 1
        assert hands[0].final_action == "BUST"
        assert hands[0].outcome == "LOSS"
        assert hands[0].net_units == -1.0


class TestResolveRoundDouble:
    """Test DOUBLE action"""
    
    def test_double_bet_doubled(self, rules_das_ls, fixed_draw_sequence):
        """DOUBLE: bet should be doubled"""
        hands = resolve_round(
            initial_player_cards=["10", "A"],  # 10+A = 21, but not BJ (not initial 2 cards)
            dealer_upcard="6",
            dealer_hole_card="K",
            actions=["DOUBLE"],
            bet_units=1.0,
            rules=rules_das_ls,
            draw_fn=fixed_draw_sequence,
        )
        
        assert len(hands) == 1
        assert hands[0].final_action == "DOUBLE"
        assert hands[0].bet_units == 2.0
    
    def test_double_exactly_one_card(self, rules_das_ls, fixed_draw_sequence):
        """DOUBLE: exactly one card drawn"""
        hands = resolve_round(
            initial_player_cards=["10", "A"],
            dealer_upcard="6",
            dealer_hole_card="K",
            actions=["DOUBLE"],
            bet_units=1.0,
            rules=rules_das_ls,
            draw_fn=fixed_draw_sequence,
        )
        
        assert len(hands) == 1
        # Initial 2 cards + 1 from double = 3 total
        assert len(hands[0].player_cards) == 3


class TestResolveRoundSplit:
    """Test SPLIT action"""
    
    def test_split_creates_two_hands(self, rules_das_ls, fixed_draw_sequence):
        """SPLIT: creates two hands"""
        hands = resolve_round(
            initial_player_cards=["8", "8"],
            dealer_upcard="6",
            dealer_hole_card="K",
            actions=["SPLIT", "STAND", "STAND"],
            bet_units=1.0,
            rules=rules_das_ls,
            draw_fn=fixed_draw_sequence,
        )
        
        assert len(hands) == 2
        assert hands[0].split_index == 0
        assert hands[1].split_index == 1
        assert hands[0].total_split_hands == 2
        assert hands[1].total_split_hands == 2
    
    def test_split_equal_bets(self, rules_das_ls, fixed_draw_sequence):
        """SPLIT: each hand gets equal bet"""
        hands = resolve_round(
            initial_player_cards=["8", "8"],
            dealer_upcard="6",
            dealer_hole_card="K",
            actions=["SPLIT", "STAND", "STAND"],
            bet_units=2.0,
            rules=rules_das_ls,
            draw_fn=fixed_draw_sequence,
        )
        
        assert len(hands) == 2
        assert hands[0].bet_units == 2.0
        assert hands[1].bet_units == 2.0
    
    def test_split_shared_round_id(self, rules_das_ls, fixed_draw_sequence):
        """SPLIT: all hands share same round_id"""
        hands = resolve_round(
            initial_player_cards=["8", "8"],
            dealer_upcard="6",
            dealer_hole_card="K",
            actions=["SPLIT", "STAND", "STAND"],
            bet_units=1.0,
            rules=rules_das_ls,
            draw_fn=fixed_draw_sequence,
        )
        
        assert len(hands) == 2
        assert hands[0].round_id == hands[1].round_id
    
    def test_split_unique_hand_ids(self, rules_das_ls, fixed_draw_sequence):
        """SPLIT: each hand has unique hand_id"""
        hands = resolve_round(
            initial_player_cards=["8", "8"],
            dealer_upcard="6",
            dealer_hole_card="K",
            actions=["SPLIT", "STAND", "STAND"],
            bet_units=1.0,
            rules=rules_das_ls,
            draw_fn=fixed_draw_sequence,
        )
        
        assert len(hands) == 2
        assert hands[0].hand_id != hands[1].hand_id
    
    def test_split_is_split_hand_flag(self, rules_das_ls, fixed_draw_sequence):
        """SPLIT: subhands have is_split_hand=True"""
        hands = resolve_round(
            initial_player_cards=["8", "8"],
            dealer_upcard="6",
            dealer_hole_card="K",
            actions=["SPLIT", "STAND", "STAND"],
            bet_units=1.0,
            rules=rules_das_ls,
            draw_fn=fixed_draw_sequence,
        )
        
        assert len(hands) == 2
        assert hands[0].is_split_hand is True
        assert hands[1].is_split_hand is True


class TestResolveRoundSurrender:
    """Test SURRENDER action"""
    
    def test_surrender_net_units(self, rules_das_ls, fixed_draw_sequence):
        """SURRENDER: net_units = -0.5 * bet_units"""
        # Dealer has 10+K = 20 (not BJ), so dealer_checked_blackjack=False
        # But late surrender is allowed when dealer_checked_blackjack=True
        # We need dealer to have 21 (BJ) so dealer_checked_blackjack=True
        hands = resolve_round(
            initial_player_cards=["10", "6"],
            dealer_upcard="A",
            dealer_hole_card="K",  # A+K = 21 (BJ), so dealer_checked_blackjack=True
            actions=["SURRENDER"],
            bet_units=2.0,
            rules=rules_das_ls,
            draw_fn=fixed_draw_sequence,
        )
        
        assert len(hands) == 1
        assert hands[0].final_action == "SURRENDER"
        assert hands[0].net_units == -1.0  # -0.5 * 2.0
    
    def test_surrender_outcome(self, rules_das_ls, fixed_draw_sequence):
        """SURRENDER: outcome is SURRENDER"""
        hands = resolve_round(
            initial_player_cards=["10", "6"],
            dealer_upcard="A",
            dealer_hole_card="K",
            actions=["SURRENDER"],
            bet_units=1.0,
            rules=rules_das_ls,
            draw_fn=fixed_draw_sequence,
        )
        
        assert len(hands) == 1
        assert hands[0].outcome == "SURRENDER"


class TestResolveRoundIllegalAction:
    """Test error handling for illegal actions"""
    
    def test_illegal_action_raises(self, rules_das_ls, fixed_draw_sequence):
        """Illegal action raises ValueError"""
        with pytest.raises(ValueError, match="Illegal action"):
            resolve_round(
                initial_player_cards=["2", "3"],
                dealer_upcard="6",
                dealer_hole_card="K",
                actions=["SPLIT"],  # Cannot split non-pair
                bet_units=1.0,
                rules=rules_das_ls,
                draw_fn=fixed_draw_sequence,
            )
    
    def test_unknown_action_raises(self, rules_das_ls, fixed_draw_sequence):
        """Unknown action string raises ValueError"""
        with pytest.raises(ValueError, match="Unknown action"):
            resolve_round(
                initial_player_cards=["10", "5"],
                dealer_upcard="6",
                dealer_hole_card="K",
                actions=["INVALID"],
                bet_units=1.0,
                rules=rules_das_ls,
                draw_fn=fixed_draw_sequence,
            )
    
    def test_exhausted_actions_raises(self, rules_das_ls, fixed_draw_sequence):
        """Exhausted action sequence raises RuntimeError"""
        with pytest.raises(RuntimeError, match="Action sequence exhausted"):
            resolve_round(
                initial_player_cards=["10", "5"],
                dealer_upcard="6",
                dealer_hole_card="K",
                actions=["HIT"],  # Need STAND after HIT
                bet_units=1.0,
                rules=rules_das_ls,
                draw_fn=fixed_draw_sequence,
            )


class TestResolveRoundComplexScenarios:
    """Complex scenarios combining multiple actions"""
    
    def test_split_then_double(self, rules_das_ls, fixed_draw_sequence):
        """SPLIT then DOUBLE on one subhand"""
        hands = resolve_round(
            initial_player_cards=["8", "8"],
            dealer_upcard="6",
            dealer_hole_card="K",
            actions=["SPLIT", "DOUBLE", "STAND"],
            bet_units=1.0,
            rules=rules_das_ls,
            draw_fn=fixed_draw_sequence,
        )
        
        assert len(hands) == 2
        # First hand: DOUBLE
        assert hands[0].final_action == "DOUBLE"
        assert hands[0].bet_units == 2.0
        # Second hand: STAND
        assert hands[1].final_action == "STAND"
        assert hands[1].bet_units == 1.0
    
    def test_split_multiple_hits(self, rules_das_ls, fixed_draw_sequence):
        """SPLIT then multiple HITs on each subhand"""
        hands = resolve_round(
            initial_player_cards=["8", "8"],
            dealer_upcard="6",
            dealer_hole_card="K",
            actions=["SPLIT", "HIT", "HIT", "STAND", "HIT", "STAND"],
            bet_units=1.0,
            rules=rules_das_ls,
            draw_fn=fixed_draw_sequence,
        )
        
        assert len(hands) == 2
        # Both hands should have more than 2 cards
        assert len(hands[0].player_cards) > 2
        assert len(hands[1].player_cards) > 2


class TestResolveRoundEdgeCases:
    """Edge cases and boundary conditions"""
    
    def test_blackjack_initial_hand(self, rules_das_ls, fixed_draw_sequence):
        """Initial blackjack (21 on 2 cards)"""
        hands = resolve_round(
            initial_player_cards=["A", "K"],
            dealer_upcard="6",
            dealer_hole_card="5",
            actions=["STAND"],
            bet_units=1.0,
            rules=rules_das_ls,
            draw_fn=fixed_draw_sequence,
        )
        
        assert len(hands) == 1
        assert hands[0].outcome == "BJ"
        assert hands[0].net_units == 1.5  # 3:2 payout
    
    def test_split_depth_tracking(self, rules_das_ls, fixed_draw_sequence):
        """split_depth increments on resplit"""
        # This test would require resplit_aces=True and multiple splits
        # For now, verify initial split has split_depth=1
        hands = resolve_round(
            initial_player_cards=["8", "8"],
            dealer_upcard="6",
            dealer_hole_card="K",
            actions=["SPLIT", "STAND", "STAND"],
            bet_units=1.0,
            rules=rules_das_ls,
            draw_fn=fixed_draw_sequence,
        )
        
        assert len(hands) == 2
        assert hands[0].split_depth == 1
        assert hands[1].split_depth == 1



class TestCardNormalizationInSplit:
    """Tests for card normalization in split validation (Bug B fix)"""
    
    def test_split_10_value_cards_normalized(self, rules_das_ls, fixed_draw_sequence):
        """Split validation uses normalized ranks (10, J, Q, K all normalize to '10')"""
        # ['Q', '10'] should be splittable because both are 10-value
        hands = resolve_round(
            initial_player_cards=["Q", "10"],
            dealer_upcard="6",
            dealer_hole_card="K",
            actions=["SPLIT", "STAND", "STAND"],
            bet_units=1.0,
            rules=rules_das_ls,
            draw_fn=fixed_draw_sequence,
        )
        
        # Should produce 2 hands (split succeeded)
        assert len(hands) == 2
        assert hands[0].is_split_hand is True
        assert hands[1].is_split_hand is True
    
    def test_split_face_cards_normalized(self, rules_das_ls, fixed_draw_sequence):
        """Face cards (J, Q, K) normalize to '10' for split purposes"""
        # ['K', 'J'] should be splittable
        hands = resolve_round(
            initial_player_cards=["K", "J"],
            dealer_upcard="6",
            dealer_hole_card="K",
            actions=["SPLIT", "STAND", "STAND"],
            bet_units=1.0,
            rules=rules_das_ls,
            draw_fn=fixed_draw_sequence,
        )
        
        assert len(hands) == 2
        assert hands[0].is_split_hand is True
        assert hands[1].is_split_hand is True
