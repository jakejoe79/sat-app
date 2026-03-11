"""Property-based tests for insurance backend logic using Hypothesis"""
import pytest
from hypothesis import given, strategies as st, assume
from insurance import (
    process_insurance, validate_insurance_amount,
    InsuranceErrorType
)


# ============================================================================
# PROPERTY-BASED TESTS
# ============================================================================

class TestInsurancePropertyBased:
    """Property-based tests for insurance logic"""
    
    # ========================================================================
    # Property 6: Insurance payout is 2:1 when dealer has blackjack
    # Validates: Requirement 2.4
    # ========================================================================
    
    @given(
        insurance_amount=st.floats(min_value=0.01, max_value=10000.0),
        original_bet=st.floats(min_value=0.02, max_value=20000.0),
        player_balance=st.floats(min_value=10000.0, max_value=1000000.0)
    )
    def test_insurance_payout_2_to_1_when_dealer_blackjack(
        self, insurance_amount, original_bet, player_balance
    ):
        """
        **Validates: Requirement 2.4**
        
        Property: Insurance payout is 2:1 when dealer has blackjack
        
        For any valid insurance amount and original bet:
        - When dealer has blackjack
        - Then payout = insurance_amount * 2
        """
        # Assume insurance amount is valid (≤ 50% of bet)
        assume(insurance_amount <= original_bet * 0.5)
        # Assume player has sufficient balance
        assume(player_balance >= insurance_amount)
        
        result = process_insurance(
            hand_id="hand1",
            insurance_amount=insurance_amount,
            original_bet=original_bet,
            player_balance=player_balance,
            dealer_has_blackjack=True
        )
        
        # Verify success
        assert result.success is True
        
        # Verify payout is exactly 2:1
        expected_payout = insurance_amount * 2
        assert result.payout == expected_payout
        
        # Verify balance calculation: balance - insurance + payout
        expected_balance = player_balance - insurance_amount + expected_payout
        assert result.new_balance == expected_balance
    
    # ========================================================================
    # Property 7: Insurance is forfeited when dealer no blackjack
    # Validates: Requirement 2.5
    # ========================================================================
    
    @given(
        insurance_amount=st.floats(min_value=0.01, max_value=10000.0),
        original_bet=st.floats(min_value=0.02, max_value=20000.0),
        player_balance=st.floats(min_value=10000.0, max_value=1000000.0)
    )
    def test_insurance_forfeited_when_no_blackjack(
        self, insurance_amount, original_bet, player_balance
    ):
        """
        **Validates: Requirement 2.5**
        
        Property: Insurance is forfeited when dealer no blackjack
        
        For any valid insurance amount and original bet:
        - When dealer does NOT have blackjack
        - Then payout = 0 (insurance forfeited)
        """
        # Assume insurance amount is valid (≤ 50% of bet)
        assume(insurance_amount <= original_bet * 0.5)
        # Assume player has sufficient balance
        assume(player_balance >= insurance_amount)
        
        result = process_insurance(
            hand_id="hand1",
            insurance_amount=insurance_amount,
            original_bet=original_bet,
            player_balance=player_balance,
            dealer_has_blackjack=False
        )
        
        # Verify success
        assert result.success is True
        
        # Verify payout is 0 (forfeited)
        assert result.payout == 0
        
        # Verify balance calculation: balance - insurance (no payout)
        expected_balance = player_balance - insurance_amount
        assert result.new_balance == expected_balance
    
    # ========================================================================
    # Property 8: Insurance amount never exceeds 50% of bet
    # Validates: Requirement 2.2
    # ========================================================================
    
    @given(
        insurance_amount=st.floats(min_value=0.0, max_value=10000.0),
        original_bet=st.floats(min_value=0.01, max_value=20000.0),
        player_balance=st.floats(min_value=0.0, max_value=1000000.0)
    )
    def test_insurance_amount_never_exceeds_50_percent(
        self, insurance_amount, original_bet, player_balance
    ):
        """
        **Validates: Requirement 2.2**
        
        Property: Insurance amount never exceeds 50% of bet
        
        For any insurance amount and original bet:
        - If insurance_amount > 50% of original_bet
        - Then validation should fail
        """
        max_allowed = original_bet * 0.5
        
        if insurance_amount > max_allowed:
            # Should fail validation
            is_valid, error_type, error_message = validate_insurance_amount(
                insurance_amount, original_bet, player_balance
            )
            assert is_valid is False
            assert error_type == InsuranceErrorType.INSURANCE_AMOUNT_EXCEEDS_LIMIT
        else:
            # Should pass validation (if balance sufficient)
            is_valid, error_type, error_message = validate_insurance_amount(
                insurance_amount, original_bet, player_balance
            )
            if player_balance >= insurance_amount:
                assert is_valid is True
            else:
                assert is_valid is False
                assert error_type == InsuranceErrorType.INSUFFICIENT_BALANCE
    
    # ========================================================================
    # Additional Property Tests
    # ========================================================================
    
    @given(
        insurance_amount=st.floats(min_value=0.01, max_value=10000.0),
        original_bet=st.floats(min_value=0.02, max_value=20000.0),
        player_balance=st.floats(min_value=10000.0, max_value=1000000.0)
    )
    def test_insurance_balance_never_negative(
        self, insurance_amount, original_bet, player_balance
    ):
        """
        Property: Player balance should never go negative after insurance
        
        For any valid insurance decision:
        - new_balance >= 0
        """
        # Assume insurance amount is valid
        assume(insurance_amount <= original_bet * 0.5)
        assume(player_balance >= insurance_amount)
        
        # Test both dealer blackjack and no blackjack cases
        for dealer_has_blackjack in [True, False]:
            result = process_insurance(
                hand_id="hand1",
                insurance_amount=insurance_amount,
                original_bet=original_bet,
                player_balance=player_balance,
                dealer_has_blackjack=dealer_has_blackjack
            )
            
            assert result.success is True
            assert result.new_balance >= 0
    
    @given(
        insurance_amount=st.floats(min_value=0.01, max_value=10000.0),
        original_bet=st.floats(min_value=0.02, max_value=20000.0),
        player_balance=st.floats(min_value=10000.0, max_value=1000000.0)
    )
    def test_insurance_payout_consistency(
        self, insurance_amount, original_bet, player_balance
    ):
        """
        Property: Insurance payout is consistent with dealer outcome
        
        For any insurance decision:
        - If dealer has blackjack: payout = insurance_amount * 2
        - If dealer no blackjack: payout = 0
        - new_balance = player_balance - insurance_amount + payout
        """
        # Assume insurance amount is valid
        assume(insurance_amount <= original_bet * 0.5)
        assume(player_balance >= insurance_amount)
        
        # Test with dealer blackjack
        result_bj = process_insurance(
            hand_id="hand1",
            insurance_amount=insurance_amount,
            original_bet=original_bet,
            player_balance=player_balance,
            dealer_has_blackjack=True
        )
        
        # Test without dealer blackjack
        result_no_bj = process_insurance(
            hand_id="hand1",
            insurance_amount=insurance_amount,
            original_bet=original_bet,
            player_balance=player_balance,
            dealer_has_blackjack=False
        )
        
        # Verify both succeed
        assert result_bj.success is True
        assert result_no_bj.success is True
        
        # Verify payout difference (with floating point tolerance)
        payout_difference = result_bj.payout - result_no_bj.payout
        expected_payout_diff = insurance_amount * 2
        assert abs(payout_difference - expected_payout_diff) < 1e-9
        
        # Verify balance difference (with floating point tolerance)
        balance_difference = result_bj.new_balance - result_no_bj.new_balance
        expected_balance_diff = insurance_amount * 2
        assert abs(balance_difference - expected_balance_diff) < 1e-9
    
    @given(
        original_bet=st.floats(min_value=0.01, max_value=20000.0)
    )
    def test_max_insurance_is_exactly_half_bet(self, original_bet):
        """
        Property: Maximum insurance amount is exactly 50% of original bet
        
        For any original bet:
        - max_insurance = original_bet * 0.5
        """
        max_insurance = original_bet * 0.5
        
        # Insurance at max should be valid
        is_valid, error_type, _ = validate_insurance_amount(
            max_insurance, original_bet, max_insurance + 1000.0
        )
        assert is_valid is True
        
        # Insurance just above max should be invalid
        just_above_max = max_insurance + 0.01
        is_valid, error_type, _ = validate_insurance_amount(
            just_above_max, original_bet, just_above_max + 1000.0
        )
        assert is_valid is False
        assert error_type == InsuranceErrorType.INSURANCE_AMOUNT_EXCEEDS_LIMIT
    
    @given(
        insurance_amount=st.floats(min_value=0.01, max_value=10000.0),
        original_bet=st.floats(min_value=0.02, max_value=20000.0)
    )
    def test_insurance_declined_zero_amount(self, insurance_amount, original_bet):
        """
        Property: Insurance with amount=0 is always declined
        
        For any original bet:
        - insurance_amount = 0 means insurance declined
        - payout = 0
        - new_balance = player_balance (unchanged)
        """
        player_balance = 10000.0
        
        result = process_insurance(
            hand_id="hand1",
            insurance_amount=0,
            original_bet=original_bet,
            player_balance=player_balance,
            dealer_has_blackjack=True  # Even if dealer has blackjack
        )
        
        assert result.success is True
        assert result.insurance_amount == 0
        assert result.payout == 0
        assert result.new_balance == player_balance


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
