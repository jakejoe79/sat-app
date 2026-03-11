"""Property-based tests for surrender backend logic using Hypothesis"""
import pytest
from hypothesis import given, strategies as st, assume
from surrender import (
    process_surrender, can_surrender, validate_surrender,
    SurrenderErrorType
)


# ============================================================================
# PROPERTY-BASED TESTS
# ============================================================================

class TestSurrenderPropertyBased:
    """Property-based tests for surrender logic"""
    
    # ========================================================================
    # Property 9: Surrender returns exactly 50% of bet
    # Validates: Requirement 3.2
    # ========================================================================
    
    @given(
        original_bet=st.floats(min_value=0.01, max_value=100000.0),
        player_balance=st.floats(min_value=0.0, max_value=1000000.0)
    )
    def test_surrender_returns_exactly_50_percent(
        self, original_bet, player_balance
    ):
        """
        **Validates: Requirement 3.2**
        
        Property: Surrender returns exactly 50% of bet
        
        For any original bet:
        - refund_amount = original_bet * 0.5
        - new_balance = player_balance + refund_amount
        """
        result = process_surrender(
            hand_id="hand1",
            original_bet=original_bet,
            player_balance=player_balance
        )
        
        # Verify success
        assert result.success is True
        
        # Verify refund is exactly 50%
        expected_refund = original_bet * 0.5
        assert result.refund_amount == expected_refund
        
        # Verify balance calculation
        expected_balance = player_balance + expected_refund
        assert result.new_balance == expected_balance
    
    # ========================================================================
    # Property 10: Surrender only available on first action
    # Validates: Requirement 3.4
    # ========================================================================
    
    @given(
        action_count=st.integers(min_value=0, max_value=10)
    )
    def test_surrender_only_available_on_first_action(self, action_count):
        """
        **Validates: Requirement 3.4**
        
        Property: Surrender only available on first action
        
        For any action history:
        - If action_count == 0: surrender allowed
        - If action_count > 0: surrender not allowed
        """
        # Create action history
        action_history = ["HIT"] * action_count
        
        can_surr, error_type, error_message = can_surrender(
            hand_cards_count=2,
            action_history=action_history
        )
        
        if action_count == 0:
            # Should allow surrender
            assert can_surr is True
            assert error_type is None
        else:
            # Should not allow surrender
            assert can_surr is False
            assert error_type == SurrenderErrorType.HAND_ALREADY_ACTED
    
    # ========================================================================
    # Additional Property Tests
    # ========================================================================
    
    @given(
        original_bet=st.floats(min_value=0.01, max_value=100000.0),
        player_balance=st.floats(min_value=0.0, max_value=1000000.0)
    )
    def test_surrender_balance_never_negative(
        self, original_bet, player_balance
    ):
        """
        Property: Player balance should never go negative after surrender
        
        For any surrender decision:
        - new_balance >= 0
        """
        result = process_surrender(
            hand_id="hand1",
            original_bet=original_bet,
            player_balance=player_balance
        )
        
        assert result.success is True
        assert result.new_balance >= 0
    
    @given(
        original_bet=st.floats(min_value=0.01, max_value=100000.0),
        player_balance=st.floats(min_value=0.0, max_value=1000000.0)
    )
    def test_surrender_refund_is_half_of_bet(
        self, original_bet, player_balance
    ):
        """
        Property: Refund amount is always exactly half of original bet
        
        For any original bet:
        - refund_amount = original_bet / 2
        """
        result = process_surrender(
            hand_id="hand1",
            original_bet=original_bet,
            player_balance=player_balance
        )
        
        assert result.success is True
        assert result.refund_amount == original_bet / 2
    
    @given(
        original_bet=st.floats(min_value=0.01, max_value=100000.0),
        player_balance=st.floats(min_value=0.0, max_value=1000000.0)
    )
    def test_surrender_balance_increases_by_refund(
        self, original_bet, player_balance
    ):
        """
        Property: Player balance increases by exactly the refund amount
        
        For any surrender:
        - new_balance - player_balance = refund_amount
        """
        result = process_surrender(
            hand_id="hand1",
            original_bet=original_bet,
            player_balance=player_balance
        )
        
        assert result.success is True
        balance_increase = result.new_balance - player_balance
        # Use approximate equality for floating point comparison
        assert abs(balance_increase - result.refund_amount) < 1e-9
    
    @given(
        card_count=st.integers(min_value=1, max_value=10)
    )
    def test_surrender_only_with_two_cards(self, card_count):
        """
        Property: Surrender only allowed with exactly 2 cards
        
        For any card count:
        - If card_count == 2: surrender allowed
        - If card_count != 2: surrender not allowed
        """
        can_surr, error_type, error_message = can_surrender(
            hand_cards_count=card_count,
            action_history=[]
        )
        
        if card_count == 2:
            # Should allow surrender
            assert can_surr is True
            assert error_type is None
        else:
            # Should not allow surrender
            assert can_surr is False
            assert error_type == SurrenderErrorType.INVALID_CARD_COUNT
    
    @given(
        original_bet=st.floats(min_value=0.01, max_value=100000.0),
        player_balance=st.floats(min_value=0.0, max_value=1000000.0)
    )
    def test_surrender_multiple_sequential_hands(
        self, original_bet, player_balance
    ):
        """
        Property: Multiple sequential surrenders maintain correct balance
        
        For multiple hands:
        - Each surrender returns 50% of its bet
        - Balances accumulate correctly
        """
        # First surrender
        result1 = process_surrender(
            hand_id="hand1",
            original_bet=original_bet,
            player_balance=player_balance
        )
        assert result1.success is True
        balance_after_1 = result1.new_balance
        
        # Second surrender
        result2 = process_surrender(
            hand_id="hand2",
            original_bet=original_bet,
            player_balance=balance_after_1
        )
        assert result2.success is True
        balance_after_2 = result2.new_balance
        
        # Verify cumulative balance (with floating point tolerance)
        expected_total_refund = (original_bet * 0.5) * 2
        expected_final_balance = player_balance + expected_total_refund
        assert abs(balance_after_2 - expected_final_balance) < 1e-9
    
    @given(
        hand_cards_count=st.integers(min_value=1, max_value=10),
        action_count=st.integers(min_value=0, max_value=5)
    )
    def test_surrender_validation_comprehensive(
        self, hand_cards_count, action_count
    ):
        """
        Property: Surrender validation is consistent
        
        For any hand state:
        - Validation should be deterministic
        - Same inputs should produce same results
        """
        action_history = ["HIT"] * action_count
        
        # First validation
        is_valid_1, error_type_1, _ = validate_surrender(
            hand_id="hand1",
            hand_cards_count=hand_cards_count,
            action_history=action_history,
            hand_status="active",
            original_bet=100.0
        )
        
        # Second validation (should be identical)
        is_valid_2, error_type_2, _ = validate_surrender(
            hand_id="hand1",
            hand_cards_count=hand_cards_count,
            action_history=action_history,
            hand_status="active",
            original_bet=100.0
        )
        
        # Results should be identical
        assert is_valid_1 == is_valid_2
        assert error_type_1 == error_type_2
    
    @given(
        original_bet=st.floats(min_value=0.01, max_value=100000.0)
    )
    def test_surrender_refund_is_deterministic(self, original_bet):
        """
        Property: Refund calculation is deterministic
        
        For any original bet:
        - refund = original_bet * 0.5 (always)
        """
        player_balance = 10000.0
        
        # Calculate refund multiple times
        refunds = []
        for _ in range(5):
            result = process_surrender(
                hand_id="hand1",
                original_bet=original_bet,
                player_balance=player_balance
            )
            refunds.append(result.refund_amount)
        
        # All refunds should be identical
        expected_refund = original_bet * 0.5
        for refund in refunds:
            assert refund == expected_refund
    
    @given(
        original_bet=st.floats(min_value=0.01, max_value=100000.0),
        player_balance=st.floats(min_value=0.0, max_value=1000000.0)
    )
    def test_surrender_preserves_hand_id(
        self, original_bet, player_balance
    ):
        """
        Property: Surrender result preserves hand ID
        
        For any surrender:
        - result.hand_id == input hand_id
        """
        hand_id = "unique-hand-id-12345"
        
        result = process_surrender(
            hand_id=hand_id,
            original_bet=original_bet,
            player_balance=player_balance
        )
        
        assert result.success is True
        assert result.hand_id == hand_id
    
    @given(
        original_bet=st.floats(min_value=0.01, max_value=100000.0),
        player_balance=st.floats(min_value=0.0, max_value=1000000.0)
    )
    def test_surrender_timestamp_always_present(
        self, original_bet, player_balance
    ):
        """
        Property: Surrender result always includes timestamp
        
        For any surrender:
        - result.timestamp > 0
        """
        result = process_surrender(
            hand_id="hand1",
            original_bet=original_bet,
            player_balance=player_balance
        )
        
        assert result.success is True
        assert result.timestamp is not None
        assert result.timestamp > 0
    
    @given(
        original_bet=st.floats(min_value=0.01, max_value=100000.0),
        player_balance=st.floats(min_value=0.0, max_value=1000000.0)
    )
    def test_surrender_always_succeeds_with_valid_inputs(
        self, original_bet, player_balance
    ):
        """
        Property: Surrender always succeeds with valid inputs
        
        For any valid inputs:
        - result.success == True
        - result.error == None
        """
        result = process_surrender(
            hand_id="hand1",
            original_bet=original_bet,
            player_balance=player_balance
        )
        
        assert result.success is True
        assert result.error is None
        assert result.error_message is None
    
    @given(
        original_bet=st.floats(min_value=0.01, max_value=100000.0),
        player_balance=st.floats(min_value=0.0, max_value=1000000.0)
    )
    def test_surrender_refund_plus_balance_equals_new_balance(
        self, original_bet, player_balance
    ):
        """
        Property: new_balance = player_balance + refund_amount
        
        For any surrender:
        - new_balance = player_balance + (original_bet * 0.5)
        """
        result = process_surrender(
            hand_id="hand1",
            original_bet=original_bet,
            player_balance=player_balance
        )
        
        assert result.success is True
        expected_new_balance = player_balance + (original_bet * 0.5)
        # Use approximate equality for floating point comparison
        assert abs(result.new_balance - expected_new_balance) < 1e-9


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

