"""
Unit tests for Phase 2 RulesPreset helper functions
Tests can_double, can_split, can_surrender with various rule combinations
"""
import pytest
from rules import (
    RulesPreset, ShoeModel, SurrenderType, HandState,
    can_double, can_split, can_surrender,
    get_rules
)


# ============================================================================
# FIXTURES
# ============================================================================

@pytest.fixture
def rules_das_ls():
    """Standard rules: DAS, Late Surrender, 3:2 BJ"""
    return RulesPreset(
        rules_id="test_das_ls",
        num_decks=6,
        dealer_hits_soft_17=True,
        double_after_split=True,
        blackjack_payout=1.5,
        surrender_type=SurrenderType.LATE,
        double_any_two=True,
        max_split_hands=4,
        resplit_aces=False,
        hit_split_aces=False,
    )


@pytest.fixture
def rules_no_das():
    """No DAS: double_after_split=False"""
    return RulesPreset(
        rules_id="test_no_das",
        num_decks=6,
        dealer_hits_soft_17=True,
        double_after_split=False,
        blackjack_payout=1.5,
        surrender_type=SurrenderType.LATE,
        double_any_two=True,
        max_split_hands=4,
        resplit_aces=False,
        hit_split_aces=False,
    )


@pytest.fixture
def rules_no_surrender():
    """No surrender"""
    return RulesPreset(
        rules_id="test_no_surrender",
        num_decks=6,
        dealer_hits_soft_17=True,
        double_after_split=True,
        blackjack_payout=1.5,
        surrender_type=SurrenderType.NONE,
        double_any_two=True,
        max_split_hands=4,
        resplit_aces=False,
        hit_split_aces=False,
    )


@pytest.fixture
def rules_early_surrender():
    """Early surrender only"""
    return RulesPreset(
        rules_id="test_early_surrender",
        num_decks=6,
        dealer_hits_soft_17=True,
        double_after_split=True,
        blackjack_payout=1.5,
        surrender_type=SurrenderType.EARLY,
        double_any_two=True,
        max_split_hands=4,
        resplit_aces=False,
        hit_split_aces=False,
    )


@pytest.fixture
def rules_late_surrender():
    """Late surrender only"""
    return RulesPreset(
        rules_id="test_late_surrender",
        num_decks=6,
        dealer_hits_soft_17=True,
        double_after_split=True,
        blackjack_payout=1.5,
        surrender_type=SurrenderType.LATE,
        double_any_two=True,
        max_split_hands=4,
        resplit_aces=False,
        hit_split_aces=False,
    )


@pytest.fixture
def rules_resplit_aces():
    """Allow resplitting aces"""
    return RulesPreset(
        rules_id="test_resplit_aces",
        num_decks=6,
        dealer_hits_soft_17=True,
        double_after_split=True,
        blackjack_payout=1.5,
        surrender_type=SurrenderType.LATE,
        double_any_two=True,
        max_split_hands=4,
        resplit_aces=True,
        hit_split_aces=True,
    )


@pytest.fixture
def rules_double_9_10_11_only():
    """Only allow double on 9, 10, 11"""
    return RulesPreset(
        rules_id="test_double_9_10_11",
        num_decks=6,
        dealer_hits_soft_17=True,
        double_after_split=True,
        blackjack_payout=1.5,
        surrender_type=SurrenderType.LATE,
        double_any_two=False,  # Restrict to 9, 10, 11
        max_split_hands=4,
        resplit_aces=False,
        hit_split_aces=False,
    )


# ============================================================================
# TESTS: can_double()
# ============================================================================

class TestCanDouble:
    """Test can_double() helper function"""
    
    def test_double_on_initial_hand(self, rules_das_ls):
        """Can double on initial 2-card hand"""
        state = HandState(player_cards=["10", "5"], dealer_upcard="6")
        assert can_double(rules_das_ls, state) is True
        
        state = HandState(player_cards=["A", "6"], dealer_upcard="6")
        assert can_double(rules_das_ls, state) is True
        
        state = HandState(player_cards=["8", "8"], dealer_upcard="6")
        assert can_double(rules_das_ls, state) is True
    
    def test_cannot_double_with_more_than_2_cards(self, rules_das_ls):
        """Cannot double if more than 2 cards"""
        state = HandState(player_cards=["10", "5", "3"], dealer_upcard="6")
        assert can_double(rules_das_ls, state) is False
        
        state = HandState(player_cards=["A", "6", "2"], dealer_upcard="6")
        assert can_double(rules_das_ls, state) is False
    
    def test_cannot_double_with_1_card(self, rules_das_ls):
        """Cannot double with only 1 card"""
        state = HandState(player_cards=["10"], dealer_upcard="6")
        assert can_double(rules_das_ls, state) is False
    
    def test_double_after_split_allowed(self, rules_das_ls):
        """Can double after split when DAS=True"""
        state = HandState(player_cards=["8", "5"], dealer_upcard="6", is_split_hand=True)
        assert can_double(rules_das_ls, state) is True
        
        state = HandState(player_cards=["10", "6"], dealer_upcard="6", is_split_hand=True)
        assert can_double(rules_das_ls, state) is True
    
    def test_double_after_split_not_allowed(self, rules_no_das):
        """Cannot double after split when DAS=False"""
        state = HandState(player_cards=["8", "5"], dealer_upcard="6", is_split_hand=True)
        assert can_double(rules_no_das, state) is False
        
        state = HandState(player_cards=["10", "6"], dealer_upcard="6", is_split_hand=True)
        assert can_double(rules_no_das, state) is False
    
    def test_double_after_split_aces_not_allowed(self, rules_das_ls):
        """Cannot double split aces when hit_split_aces=False"""
        state = HandState(player_cards=["A", "A"], dealer_upcard="6", is_split_hand=True)
        assert can_double(rules_das_ls, state) is False
    
    def test_double_after_split_aces_allowed(self, rules_resplit_aces):
        """Can double split aces when hit_split_aces=True"""
        state = HandState(player_cards=["A", "A"], dealer_upcard="6", is_split_hand=True)
        assert can_double(rules_resplit_aces, state) is True
    
    def test_double_restricted_to_9_10_11(self, rules_double_9_10_11_only):
        """When double_any_two=False, only allow 9, 10, 11"""
        # 9: 4+5
        state = HandState(player_cards=["4", "5"], dealer_upcard="6")
        assert can_double(rules_double_9_10_11_only, state) is True
        
        # 10: 5+5, 6+4, etc.
        state = HandState(player_cards=["5", "5"], dealer_upcard="6")
        assert can_double(rules_double_9_10_11_only, state) is True
        
        state = HandState(player_cards=["6", "4"], dealer_upcard="6")
        assert can_double(rules_double_9_10_11_only, state) is True
        
        # 11: 6+5, 10+A, etc.
        state = HandState(player_cards=["6", "5"], dealer_upcard="6")
        assert can_double(rules_double_9_10_11_only, state) is True
        
        state = HandState(player_cards=["10", "A"], dealer_upcard="6")
        assert can_double(rules_double_9_10_11_only, state) is True
        
        # 8: 3+5 (not allowed)
        state = HandState(player_cards=["3", "5"], dealer_upcard="6")
        assert can_double(rules_double_9_10_11_only, state) is False
        
        # 12: 6+6 (not allowed)
        state = HandState(player_cards=["6", "6"], dealer_upcard="6")
        assert can_double(rules_double_9_10_11_only, state) is False


# ============================================================================
# TESTS: can_split()
# ============================================================================

class TestCanSplit:
    """Test can_split() helper function"""
    
    def test_split_matching_ranks(self, rules_das_ls):
        """Can split matching ranks"""
        state = HandState(player_cards=["8", "8"], dealer_upcard="6")
        assert can_split(rules_das_ls, state) is True
        
        state = HandState(player_cards=["10", "10"], dealer_upcard="6")
        assert can_split(rules_das_ls, state) is True
        
        state = HandState(player_cards=["K", "Q"], dealer_upcard="6")
        assert can_split(rules_das_ls, state) is True
        
        state = HandState(player_cards=["A", "A"], dealer_upcard="6")
        assert can_split(rules_das_ls, state) is True
    
    def test_cannot_split_non_matching_ranks(self, rules_das_ls):
        """Cannot split non-matching ranks"""
        state = HandState(player_cards=["8", "9"], dealer_upcard="6")
        assert can_split(rules_das_ls, state) is False
        
        state = HandState(player_cards=["10", "9"], dealer_upcard="6")
        assert can_split(rules_das_ls, state) is False
        
        state = HandState(player_cards=["A", "K"], dealer_upcard="6")
        assert can_split(rules_das_ls, state) is False
    
    def test_cannot_split_with_more_than_2_cards(self, rules_das_ls):
        """Cannot split with more than 2 cards"""
        state = HandState(player_cards=["8", "8", "3"], dealer_upcard="6")
        assert can_split(rules_das_ls, state) is False
    
    def test_cannot_split_with_1_card(self, rules_das_ls):
        """Cannot split with only 1 card"""
        state = HandState(player_cards=["8"], dealer_upcard="6")
        assert can_split(rules_das_ls, state) is False
    
    def test_split_respects_max_split_hands(self, rules_das_ls):
        """Cannot split if max_split_hands reached"""
        # max_split_hands=4, so can split up to 3 times (4 hands total)
        state = HandState(player_cards=["8", "8"], dealer_upcard="6", num_split_hands_existing=1)
        assert can_split(rules_das_ls, state) is True
        
        state = HandState(player_cards=["8", "8"], dealer_upcard="6", num_split_hands_existing=2)
        assert can_split(rules_das_ls, state) is True
        
        state = HandState(player_cards=["8", "8"], dealer_upcard="6", num_split_hands_existing=3)
        assert can_split(rules_das_ls, state) is True
        
        state = HandState(player_cards=["8", "8"], dealer_upcard="6", num_split_hands_existing=4)
        assert can_split(rules_das_ls, state) is False
    
    def test_cannot_resplit_aces_when_not_allowed(self, rules_das_ls):
        """Cannot resplit aces when resplit_aces=False"""
        # First split of aces is OK
        state = HandState(player_cards=["A", "A"], dealer_upcard="6", split_depth=0)
        assert can_split(rules_das_ls, state) is True
        
        # Resplit of aces is not OK
        state = HandState(player_cards=["A", "A"], dealer_upcard="6", split_depth=1)
        assert can_split(rules_das_ls, state) is False
    
    def test_can_resplit_aces_when_allowed(self, rules_resplit_aces):
        """Can resplit aces when resplit_aces=True"""
        state = HandState(player_cards=["A", "A"], dealer_upcard="6", split_depth=0)
        assert can_split(rules_resplit_aces, state) is True
        
        state = HandState(player_cards=["A", "A"], dealer_upcard="6", split_depth=1)
        assert can_split(rules_resplit_aces, state) is True
        
        state = HandState(player_cards=["A", "A"], dealer_upcard="6", split_depth=2)
        assert can_split(rules_resplit_aces, state) is True
    
    def test_face_cards_normalize_to_10(self, rules_das_ls):
        """Face cards (T, J, Q, K) normalize to 10-value"""
        state = HandState(player_cards=["10", "J"], dealer_upcard="6")
        assert can_split(rules_das_ls, state) is True
        
        state = HandState(player_cards=["Q", "K"], dealer_upcard="6")
        assert can_split(rules_das_ls, state) is True
        
        state = HandState(player_cards=["T", "10"], dealer_upcard="6")
        assert can_split(rules_das_ls, state) is True


# ============================================================================
# TESTS: can_surrender()
# ============================================================================

class TestCanSurrender:
    """Test can_surrender() helper function"""
    
    def test_late_surrender_allowed(self, rules_das_ls):
        """Late surrender allowed when surrender_type=LATE"""
        state = HandState(player_cards=["10", "6"], dealer_upcard="10", dealer_checked_blackjack=True)
        assert can_surrender(rules_das_ls, state) is True
    
    def test_early_surrender_not_allowed_with_late(self, rules_das_ls):
        """Early surrender not allowed when surrender_type=LATE"""
        state = HandState(player_cards=["10", "6"], dealer_upcard="10", dealer_checked_blackjack=False)
        assert can_surrender(rules_das_ls, state) is False
    
    def test_early_surrender_allowed(self, rules_early_surrender):
        """Early surrender allowed when surrender_type=EARLY"""
        state = HandState(player_cards=["10", "6"], dealer_upcard="10", dealer_checked_blackjack=False)
        assert can_surrender(rules_early_surrender, state) is True
    
    def test_late_surrender_allowed_with_early(self, rules_early_surrender):
        """Late surrender allowed when surrender_type=EARLY"""
        state = HandState(player_cards=["10", "6"], dealer_upcard="10", dealer_checked_blackjack=True)
        assert can_surrender(rules_early_surrender, state) is True
    
    def test_no_surrender_allowed(self, rules_no_surrender):
        """No surrender allowed when surrender_type=NONE"""
        state = HandState(player_cards=["10", "6"], dealer_upcard="10", dealer_checked_blackjack=False)
        assert can_surrender(rules_no_surrender, state) is False
        
        state = HandState(player_cards=["10", "6"], dealer_upcard="10", dealer_checked_blackjack=True)
        assert can_surrender(rules_no_surrender, state) is False
    
    def test_surrender_requires_2_cards(self, rules_das_ls):
        """Cannot surrender with != 2 cards"""
        state = HandState(player_cards=["10", "6", "3"], dealer_upcard="10", dealer_checked_blackjack=True)
        assert can_surrender(rules_das_ls, state) is False
        
        state = HandState(player_cards=["10"], dealer_upcard="10", dealer_checked_blackjack=True)
        assert can_surrender(rules_das_ls, state) is False
    
    def test_surrender_no_peek_dealer(self, rules_das_ls):
        """When dealer doesn't peek, late surrender semantics apply"""
        rules_no_peek = RulesPreset(
            rules_id="test_no_peek",
            num_decks=6,
            dealer_hits_soft_17=True,
            double_after_split=True,
            blackjack_payout=1.5,
            surrender_type=SurrenderType.LATE,
            dealer_peeks_for_blackjack=False,
        )
        
        state = HandState(player_cards=["10", "6"], dealer_upcard="10", dealer_checked_blackjack=False)
        assert can_surrender(rules_no_peek, state) is True


# ============================================================================
# INTEGRATION TESTS: Multiple Rules Combinations
# ============================================================================

class TestRulesCombinations:
    """Test realistic rule combinations"""
    
    def test_standard_las_vegas_rules(self):
        """Standard Las Vegas rules: DAS, LS, 3:2 BJ"""
        rules = RulesPreset(
            rules_id="lv_standard",
            num_decks=6,
            dealer_hits_soft_17=True,
            double_after_split=True,
            blackjack_payout=1.5,
            surrender_type=SurrenderType.LATE,
            double_any_two=True,
            max_split_hands=4,
            resplit_aces=False,
            hit_split_aces=False,
        )
        
        # Can double on any 2 cards
        state = HandState(player_cards=["5", "5"], dealer_upcard="6")
        assert can_double(rules, state) is True
        
        # Can split pairs
        state = HandState(player_cards=["8", "8"], dealer_upcard="6")
        assert can_split(rules, state) is True
        
        # Can surrender late
        state = HandState(player_cards=["10", "6"], dealer_upcard="10", dealer_checked_blackjack=True)
        assert can_surrender(rules, state) is True
        
        state = HandState(player_cards=["10", "6"], dealer_upcard="10", dealer_checked_blackjack=False)
        assert can_surrender(rules, state) is False
    
    def test_restrictive_online_rules(self):
        """Restrictive online rules: no DAS, no surrender, double 9-11 only"""
        rules = RulesPreset(
            rules_id="online_restrictive",
            num_decks=6,
            dealer_hits_soft_17=True,
            double_after_split=False,
            blackjack_payout=1.5,
            surrender_type=SurrenderType.NONE,
            double_any_two=False,
            double_allowed_totals=(9, 10, 11),
            max_split_hands=4,
            resplit_aces=False,
            hit_split_aces=False,
        )
        
        # Cannot double after split
        state = HandState(player_cards=["5", "5"], dealer_upcard="6", is_split_hand=True)
        assert can_double(rules, state) is False
        
        # Can split initially
        state = HandState(player_cards=["8", "8"], dealer_upcard="6", split_depth=0)
        assert can_split(rules, state) is True
        
        # Cannot surrender
        state = HandState(player_cards=["10", "6"], dealer_upcard="10", dealer_checked_blackjack=True)
        assert can_surrender(rules, state) is False
        
        # Can only double on 9, 10, 11
        state = HandState(player_cards=["4", "5"], dealer_upcard="6")
        assert can_double(rules, state) is True  # 9
        
        state = HandState(player_cards=["5", "5"], dealer_upcard="6")
        assert can_double(rules, state) is True  # 10
        
        state = HandState(player_cards=["6", "5"], dealer_upcard="6")
        assert can_double(rules, state) is True  # 11
        
        state = HandState(player_cards=["3", "5"], dealer_upcard="6")
        assert can_double(rules, state) is False  # 8
    
    def test_permissive_rules(self):
        """Permissive rules: DAS, resplit aces, early surrender"""
        rules = RulesPreset(
            rules_id="permissive",
            num_decks=6,
            dealer_hits_soft_17=True,
            double_after_split=True,
            blackjack_payout=1.5,
            surrender_type=SurrenderType.EARLY,
            double_any_two=True,
            max_split_hands=4,
            resplit_aces=True,
            hit_split_aces=True,
        )
        
        # Can double after split
        state = HandState(player_cards=["5", "5"], dealer_upcard="6", is_split_hand=True)
        assert can_double(rules, state) is True
        
        # Can double split aces
        state = HandState(player_cards=["A", "A"], dealer_upcard="6", is_split_hand=True)
        assert can_double(rules, state) is True
        
        # Can resplit aces
        state = HandState(player_cards=["A", "A"], dealer_upcard="6", split_depth=1)
        assert can_split(rules, state) is True
        
        # Can early surrender
        state = HandState(player_cards=["10", "6"], dealer_upcard="10", dealer_checked_blackjack=False)
        assert can_surrender(rules, state) is True


# ============================================================================
# EDGE CASES
# ============================================================================

class TestEdgeCases:
    """Test edge cases and boundary conditions"""
    
    def test_empty_player_cards(self, rules_das_ls):
        """Empty player cards list"""
        state = HandState(player_cards=[], dealer_upcard="6")
        assert can_double(rules_das_ls, state) is False
        assert can_split(rules_das_ls, state) is False
    
    def test_invalid_card_values(self, rules_das_ls):
        """Invalid card values (should not crash)"""
        state = HandState(player_cards=["X", "Y"], dealer_upcard="6")
        assert can_double(rules_das_ls, state) is False
        assert can_split(rules_das_ls, state) is False
    
    def test_max_split_hands_boundary(self, rules_das_ls):
        """Test max_split_hands boundary (4 hands = 3 splits)"""
        # 1 hand: can split
        state = HandState(player_cards=["8", "8"], dealer_upcard="6", num_split_hands_existing=1)
        assert can_split(rules_das_ls, state) is True
        
        # 2 hands: can split
        state = HandState(player_cards=["8", "8"], dealer_upcard="6", num_split_hands_existing=2)
        assert can_split(rules_das_ls, state) is True
        
        # 3 hands: can split
        state = HandState(player_cards=["8", "8"], dealer_upcard="6", num_split_hands_existing=3)
        assert can_split(rules_das_ls, state) is True
        
        # 4 hands: cannot split (at limit)
        state = HandState(player_cards=["8", "8"], dealer_upcard="6", num_split_hands_existing=4)
        assert can_split(rules_das_ls, state) is False
    
    def test_soft_hand_double_9_10_11(self, rules_double_9_10_11_only):
        """Soft hands (with Ace) should still respect 9-10-11 restriction"""
        # A+8 = soft 19 (not 9, 10, or 11)
        state = HandState(player_cards=["A", "8"], dealer_upcard="6")
        assert can_double(rules_double_9_10_11_only, state) is False
        
        # A+4 = soft 15 (not 9, 10, or 11)
        state = HandState(player_cards=["A", "4"], dealer_upcard="6")
        assert can_double(rules_double_9_10_11_only, state) is False



class TestAllowedActions:
    """Test allowed_actions() matrix and legality"""
    
    def test_allowed_actions_always_includes_hit_stand(self, rules_das_ls):
        """HIT and STAND are always legal"""
        from rules import allowed_actions, Action
        
        state = HandState(player_cards=["2", "3"], dealer_upcard="6")
        actions = allowed_actions(rules_das_ls, state)
        
        assert Action.HIT in actions
        assert Action.STAND in actions
    
    def test_allowed_actions_split_pair_under_cap(self, rules_das_ls):
        """Split pair when under max_split_hands"""
        from rules import allowed_actions, Action
        
        state = HandState(
            player_cards=["8", "8"],
            dealer_upcard="6",
            num_split_hands_existing=1
        )
        actions = allowed_actions(rules_das_ls, state)
        
        assert Action.SPLIT in actions
    
    def test_allowed_actions_split_pair_at_cap(self, rules_das_ls):
        """Cannot split when at max_split_hands"""
        from rules import allowed_actions, Action
        
        state = HandState(
            player_cards=["8", "8"],
            dealer_upcard="6",
            num_split_hands_existing=4  # At max
        )
        actions = allowed_actions(rules_das_ls, state)
        
        assert Action.SPLIT not in actions
    
    def test_allowed_actions_double_initial_hand(self, rules_das_ls):
        """DOUBLE allowed on initial hand"""
        from rules import allowed_actions, Action
        
        state = HandState(player_cards=["10", "1"], dealer_upcard="6")
        actions = allowed_actions(rules_das_ls, state)
        
        assert Action.DOUBLE in actions
    
    def test_allowed_actions_double_after_split_allowed(self, rules_das_ls):
        """DOUBLE allowed after split when DAS=True"""
        from rules import allowed_actions, Action
        
        state = HandState(
            player_cards=["10", "1"],
            dealer_upcard="6",
            is_split_hand=True
        )
        actions = allowed_actions(rules_das_ls, state)
        
        assert Action.DOUBLE in actions
    
    def test_allowed_actions_double_after_split_disallowed(self, rules_no_das):
        """DOUBLE not allowed after split when DAS=False"""
        from rules import allowed_actions, Action
        
        state = HandState(
            player_cards=["10", "1"],
            dealer_upcard="6",
            is_split_hand=True
        )
        actions = allowed_actions(rules_no_das, state)
        
        assert Action.DOUBLE not in actions
    
    def test_allowed_actions_early_surrender_before_check(self, rules_early_surrender):
        """Early surrender allowed before dealer checks"""
        from rules import allowed_actions, Action
        
        state = HandState(
            player_cards=["10", "6"],
            dealer_upcard="10",
            dealer_checked_blackjack=False
        )
        actions = allowed_actions(rules_early_surrender, state)
        
        assert Action.SURRENDER in actions
    
    def test_allowed_actions_early_surrender_after_check(self, rules_early_surrender):
        """Early surrender not allowed after dealer checks"""
        from rules import allowed_actions, Action
        
        state = HandState(
            player_cards=["10", "6"],
            dealer_upcard="10",
            dealer_checked_blackjack=True  # Dealer has checked
        )
        actions = allowed_actions(rules_early_surrender, state)
        
        # Early surrender only allowed BEFORE check, not after
        assert Action.SURRENDER not in actions
    
    def test_allowed_actions_late_surrender_after_check(self, rules_late_surrender):
        """Late surrender allowed after dealer checks"""
        from rules import allowed_actions, Action
        
        state = HandState(
            player_cards=["10", "6"],
            dealer_upcard="10",
            dealer_checked_blackjack=True
        )
        actions = allowed_actions(rules_late_surrender, state)
        
        assert Action.SURRENDER in actions
    
    def test_allowed_actions_late_surrender_before_check(self, rules_late_surrender):
        """Late surrender not allowed before dealer checks"""
        from rules import allowed_actions, Action
        
        state = HandState(
            player_cards=["10", "6"],
            dealer_upcard="10",
            dealer_checked_blackjack=False
        )
        actions = allowed_actions(rules_late_surrender, state)
        
        assert Action.SURRENDER not in actions


class TestStrategyFallback:
    """Test strategy fallback behavior when preferred action is illegal"""
    
    def test_fallback_split_to_double(self):
        """Preferred SPLIT but illegal -> fallback to DOUBLE"""
        from strategy import StrategyTable, FALLBACK_PRIORITY
        from rules import Action, RulesPreset, SurrenderType
        
        # Create a rules preset where SPLIT is not allowed
        rules = RulesPreset(
            rules_id="test",
            num_decks=6,
            dealer_hits_soft_17=True,
            double_after_split=True,
            blackjack_payout=1.5,
            max_split_hands=1,  # No splits allowed
        )
        
        strategy = StrategyTable(rules)
        
        # PAIR_8 normally recommends SPLIT
        # But with max_split_hands=1, SPLIT is illegal
        # So it should fall back to DOUBLE (next in priority)
        allowed = frozenset([Action.DOUBLE, Action.HIT, Action.STAND])
        
        action = strategy.get_action_with_gating("PAIR_8", "6", allowed)
        assert action == Action.DOUBLE
    
    def test_fallback_double_to_hit(self):
        """Preferred DOUBLE but illegal -> fallback to HIT"""
        from strategy import StrategyTable
        from rules import Action, RulesPreset, SurrenderType
        
        rules = RulesPreset(
            rules_id="test",
            num_decks=6,
            dealer_hits_soft_17=True,
            double_after_split=False,
            blackjack_payout=1.5,
            double_any_two=False,
            double_allowed_totals=(11,),  # Only 11
        )
        
        strategy = StrategyTable(rules)
        
        # HARD_10 normally recommends DOUBLE
        # But with double_allowed_totals=(11,), DOUBLE is illegal
        # So it should fall back to HIT
        allowed = frozenset([Action.HIT, Action.STAND])
        
        action = strategy.get_action_with_gating("HARD_10", "6", allowed)
        assert action == Action.HIT
    
    def test_fallback_respects_priority_order(self):
        """Fallback respects SPLIT -> DOUBLE -> HIT -> STAND -> SURRENDER order"""
        from strategy import StrategyTable, FALLBACK_PRIORITY
        from rules import Action, RulesPreset, SurrenderType
        
        rules = RulesPreset(
            rules_id="test",
            num_decks=6,
            dealer_hits_soft_17=True,
            double_after_split=True,
            blackjack_payout=1.5,
        )
        
        strategy = StrategyTable(rules)
        
        # Only STAND is allowed
        allowed = frozenset([Action.STAND])
        
        action = strategy.get_action_with_gating("HARD_12", "6", allowed)
        assert action == Action.STAND
    
    def test_fallback_never_returns_illegal_action(self):
        """Fallback never returns an action not in allowed"""
        from strategy import StrategyTable
        from rules import Action, RulesPreset, SurrenderType
        
        rules = RulesPreset(
            rules_id="test",
            num_decks=6,
            dealer_hits_soft_17=True,
            double_after_split=True,
            blackjack_payout=1.5,
        )
        
        strategy = StrategyTable(rules)
        
        # Test with various allowed sets
        test_cases = [
            frozenset([Action.HIT, Action.STAND]),
            frozenset([Action.STAND]),
            frozenset([Action.HIT]),
            frozenset([Action.DOUBLE, Action.HIT]),
        ]
        
        for allowed in test_cases:
            action = strategy.get_action_with_gating("HARD_12", "6", allowed)
            assert action in allowed, f"Action {action} not in allowed {allowed}"
