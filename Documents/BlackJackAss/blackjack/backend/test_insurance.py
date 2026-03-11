"""Unit tests for insurance backend logic"""
import pytest
from insurance import (
    InsuranceOffer, InsuranceRequest, InsuranceResult,
    InsuranceErrorType,
    validate_insurance_offer, validate_insurance_amount, validate_insurance,
    offer_insurance, process_insurance
)


# ============================================================================
# UNIT TESTS: VALIDATION FUNCTIONS
# ============================================================================

class TestValidateInsuranceOffer:
    """Tests for validate_insurance_offer function"""
    
    def test_valid_offer_with_ace(self):
        """Insurance should be valid when dealer shows Ace"""
        is_valid, error_type, error_message = validate_insurance_offer("A", 100.0)
        assert is_valid is True
        assert error_type is None
        assert error_message is None
    
    def test_invalid_offer_dealer_not_ace(self):
        """Insurance should be invalid when dealer doesn't show Ace"""
        for upcard in ["2", "3", "4", "5", "6", "7", "8", "9", "T", "J", "Q", "K"]:
            is_valid, error_type, error_message = validate_insurance_offer(upcard, 100.0)
            assert is_valid is False
            assert error_type == InsuranceErrorType.DEALER_NOT_SHOWING_ACE
            assert error_message is not None
    
    def test_invalid_offer_zero_bet(self):
        """Insurance should be invalid with zero bet"""
        is_valid, error_type, error_message = validate_insurance_offer("A", 0)
        assert is_valid is False
        assert error_type == InsuranceErrorType.INVALID_HAND_STATE
    
    def test_invalid_offer_negative_bet(self):
        """Insurance should be invalid with negative bet"""
        is_valid, error_type, error_message = validate_insurance_offer("A", -100.0)
        assert is_valid is False
        assert error_type == InsuranceErrorType.INVALID_HAND_STATE


class TestValidateInsuranceAmount:
    """Tests for validate_insurance_amount function"""
    
    def test_valid_amount_zero(self):
        """Zero insurance amount should be valid (declining insurance)"""
        is_valid, error_type, error_message = validate_insurance_amount(0, 100.0, 1000.0)
        assert is_valid is True
        assert error_type is None
    
    def test_valid_amount_half_bet(self):
        """Insurance amount equal to 50% of bet should be valid"""
        is_valid, error_type, error_message = validate_insurance_amount(50.0, 100.0, 1000.0)
        assert is_valid is True
        assert error_type is None
    
    def test_valid_amount_less_than_half(self):
        """Insurance amount less than 50% of bet should be valid"""
        is_valid, error_type, error_message = validate_insurance_amount(25.0, 100.0, 1000.0)
        assert is_valid is True
        assert error_type is None
    
    def test_invalid_amount_negative(self):
        """Negative insurance amount should be invalid"""
        is_valid, error_type, error_message = validate_insurance_amount(-10.0, 100.0, 1000.0)
        assert is_valid is False
        assert error_type == InsuranceErrorType.INSURANCE_AMOUNT_EXCEEDS_LIMIT
    
    def test_invalid_amount_exceeds_half_bet(self):
        """Insurance amount exceeding 50% of bet should be invalid"""
        is_valid, error_type, error_message = validate_insurance_amount(60.0, 100.0, 1000.0)
        assert is_valid is False
        assert error_type == InsuranceErrorType.INSURANCE_AMOUNT_EXCEEDS_LIMIT
    
    def test_invalid_amount_exceeds_balance(self):
        """Insurance amount exceeding player balance should be invalid"""
        is_valid, error_type, error_message = validate_insurance_amount(100.0, 200.0, 50.0)
        assert is_valid is False
        assert error_type == InsuranceErrorType.INSUFFICIENT_BALANCE
    
    def test_valid_amount_equals_balance(self):
        """Insurance amount equal to player balance should be valid"""
        is_valid, error_type, error_message = validate_insurance_amount(50.0, 100.0, 50.0)
        assert is_valid is True
        assert error_type is None


class TestValidateInsurance:
    """Tests for comprehensive validate_insurance function"""
    
    def test_valid_insurance_full_validation(self):
        """Valid insurance should pass full validation"""
        is_valid, error_type, error_message = validate_insurance(
            hand_id="hand1",
            dealer_upcard="A",
            original_bet=100.0,
            insurance_amount=50.0,
            player_balance=1000.0
        )
        assert is_valid is True
        assert error_type is None
    
    def test_invalid_insurance_no_ace(self):
        """Insurance should fail if dealer not showing Ace"""
        is_valid, error_type, error_message = validate_insurance(
            hand_id="hand1",
            dealer_upcard="K",
            original_bet=100.0,
            insurance_amount=50.0,
            player_balance=1000.0
        )
        assert is_valid is False
        assert error_type == InsuranceErrorType.DEALER_NOT_SHOWING_ACE
    
    def test_invalid_insurance_amount_too_high(self):
        """Insurance should fail if amount exceeds 50% of bet"""
        is_valid, error_type, error_message = validate_insurance(
            hand_id="hand1",
            dealer_upcard="A",
            original_bet=100.0,
            insurance_amount=60.0,
            player_balance=1000.0
        )
        assert is_valid is False
        assert error_type == InsuranceErrorType.INSURANCE_AMOUNT_EXCEEDS_LIMIT
    
    def test_invalid_insurance_insufficient_balance(self):
        """Insurance should fail if player has insufficient balance"""
        is_valid, error_type, error_message = validate_insurance(
            hand_id="hand1",
            dealer_upcard="A",
            original_bet=100.0,
            insurance_amount=50.0,
            player_balance=25.0
        )
        assert is_valid is False
        assert error_type == InsuranceErrorType.INSUFFICIENT_BALANCE


# ============================================================================
# UNIT TESTS: OFFER INSURANCE
# ============================================================================

class TestOfferInsurance:
    """Tests for offer_insurance function"""
    
    def test_offer_insurance_success(self):
        """Should successfully offer insurance when dealer shows Ace"""
        success, offer, error_type, error_message = offer_insurance(
            hand_id="hand1",
            dealer_upcard="A",
            original_bet=100.0
        )
        assert success is True
        assert offer is not None
        assert error_type is None
        assert error_message is None
        
        # Verify offer details
        assert offer.hand_id == "hand1"
        assert offer.dealer_upcard == "A"
        assert offer.original_bet == 100.0
        assert offer.max_insurance_amount == 50.0  # 50% of bet
    
    def test_offer_insurance_max_amount_calculation(self):
        """Max insurance amount should be exactly 50% of original bet"""
        success, offer, _, _ = offer_insurance("hand1", "A", 200.0)
        assert success is True
        assert offer.max_insurance_amount == 100.0
        
        success, offer, _, _ = offer_insurance("hand1", "A", 75.0)
        assert success is True
        assert offer.max_insurance_amount == 37.5
    
    def test_offer_insurance_failure_no_ace(self):
        """Should fail to offer insurance when dealer doesn't show Ace"""
        success, offer, error_type, error_message = offer_insurance(
            hand_id="hand1",
            dealer_upcard="K",
            original_bet=100.0
        )
        assert success is False
        assert offer is None
        assert error_type == InsuranceErrorType.DEALER_NOT_SHOWING_ACE
        assert error_message is not None


# ============================================================================
# UNIT TESTS: PROCESS INSURANCE
# ============================================================================

class TestProcessInsurance:
    """Tests for process_insurance function"""
    
    def test_process_insurance_declined(self):
        """Should handle declined insurance (amount = 0)"""
        result = process_insurance(
            hand_id="hand1",
            insurance_amount=0,
            original_bet=100.0,
            player_balance=1000.0,
            dealer_has_blackjack=True
        )
        assert result.success is True
        assert result.hand_id == "hand1"
        assert result.insurance_amount == 0
        assert result.payout == 0
        assert result.new_balance == 1000.0
    
    def test_process_insurance_accepted_dealer_blackjack(self):
        """Should pay 2:1 when dealer has blackjack"""
        result = process_insurance(
            hand_id="hand1",
            insurance_amount=50.0,
            original_bet=100.0,
            player_balance=1000.0,
            dealer_has_blackjack=True
        )
        assert result.success is True
        assert result.hand_id == "hand1"
        assert result.insurance_amount == 50.0
        assert result.dealer_has_blackjack is True
        assert result.payout == 100.0  # 50 * 2
        assert result.new_balance == 1050.0  # 1000 - 50 + 100
    
    def test_process_insurance_accepted_no_blackjack(self):
        """Should forfeit insurance when dealer has no blackjack"""
        result = process_insurance(
            hand_id="hand1",
            insurance_amount=50.0,
            original_bet=100.0,
            player_balance=1000.0,
            dealer_has_blackjack=False
        )
        assert result.success is True
        assert result.hand_id == "hand1"
        assert result.insurance_amount == 50.0
        assert result.dealer_has_blackjack is False
        assert result.payout == 0  # Forfeited
        assert result.new_balance == 950.0  # 1000 - 50
    
    def test_process_insurance_payout_2_to_1(self):
        """Payout should be exactly 2:1 when dealer has blackjack"""
        test_cases = [
            (10.0, 20.0),
            (25.0, 50.0),
            (50.0, 100.0),
            (100.0, 200.0),
        ]
        
        for insurance_amount, expected_payout in test_cases:
            result = process_insurance(
                hand_id="hand1",
                insurance_amount=insurance_amount,
                original_bet=insurance_amount * 2,  # Ensure valid amount
                player_balance=10000.0,
                dealer_has_blackjack=True
            )
            assert result.payout == expected_payout
    
    def test_process_insurance_insufficient_balance(self):
        """Should fail if player has insufficient balance"""
        result = process_insurance(
            hand_id="hand1",
            insurance_amount=100.0,
            original_bet=200.0,
            player_balance=50.0,
            dealer_has_blackjack=True
        )
        assert result.success is False
        assert result.error == InsuranceErrorType.INSUFFICIENT_BALANCE
    
    def test_process_insurance_amount_exceeds_limit(self):
        """Should fail if insurance amount exceeds 50% of bet"""
        result = process_insurance(
            hand_id="hand1",
            insurance_amount=60.0,
            original_bet=100.0,
            player_balance=1000.0,
            dealer_has_blackjack=True
        )
        assert result.success is False
        assert result.error == InsuranceErrorType.INSURANCE_AMOUNT_EXCEEDS_LIMIT


# ============================================================================
# UNIT TESTS: EDGE CASES
# ============================================================================

class TestInsuranceEdgeCases:
    """Tests for edge cases and boundary conditions"""
    
    def test_insurance_with_very_small_bet(self):
        """Should handle very small bet amounts"""
        result = process_insurance(
            hand_id="hand1",
            insurance_amount=0.01,
            original_bet=0.02,
            player_balance=1.0,
            dealer_has_blackjack=True
        )
        assert result.success is True
        assert result.payout == 0.02  # 0.01 * 2
    
    def test_insurance_with_very_large_bet(self):
        """Should handle very large bet amounts"""
        result = process_insurance(
            hand_id="hand1",
            insurance_amount=50000.0,
            original_bet=100000.0,
            player_balance=1000000.0,
            dealer_has_blackjack=True
        )
        assert result.success is True
        assert result.payout == 100000.0  # 50000 * 2
    
    def test_insurance_balance_exactly_equals_insurance_amount(self):
        """Should succeed when balance exactly equals insurance amount"""
        result = process_insurance(
            hand_id="hand1",
            insurance_amount=100.0,
            original_bet=200.0,
            player_balance=100.0,
            dealer_has_blackjack=False
        )
        assert result.success is True
        assert result.new_balance == 0.0
    
    def test_insurance_multiple_sequential_decisions(self):
        """Should handle multiple insurance decisions correctly"""
        # First hand: accept insurance, dealer has blackjack
        result1 = process_insurance(
            hand_id="hand1",
            insurance_amount=50.0,
            original_bet=100.0,
            player_balance=1000.0,
            dealer_has_blackjack=True
        )
        assert result1.new_balance == 1050.0
        
        # Second hand: accept insurance, dealer no blackjack
        result2 = process_insurance(
            hand_id="hand2",
            insurance_amount=50.0,
            original_bet=100.0,
            player_balance=result1.new_balance,
            dealer_has_blackjack=False
        )
        assert result2.new_balance == 1000.0


# ============================================================================
# UNIT TESTS: INSURANCE MODELS
# ============================================================================

class TestInsuranceModels:
    """Tests for Pydantic models"""
    
    def test_insurance_offer_model(self):
        """InsuranceOffer model should serialize correctly"""
        offer = InsuranceOffer(
            hand_id="hand1",
            dealer_upcard="A",
            original_bet=100.0,
            max_insurance_amount=50.0
        )
        assert offer.hand_id == "hand1"
        assert offer.dealer_upcard == "A"
        assert offer.original_bet == 100.0
        assert offer.max_insurance_amount == 50.0
        
        # Should be serializable
        offer_dict = offer.model_dump()
        assert offer_dict["hand_id"] == "hand1"
    
    def test_insurance_result_model_success(self):
        """InsuranceResult model should serialize success case"""
        result = InsuranceResult(
            success=True,
            hand_id="hand1",
            insurance_amount=50.0,
            dealer_has_blackjack=True,
            payout=100.0,
            new_balance=1050.0
        )
        assert result.success is True
        assert result.payout == 100.0
        
        # Should be serializable
        result_dict = result.model_dump()
        assert result_dict["success"] is True
    
    def test_insurance_result_model_error(self):
        """InsuranceResult model should serialize error case"""
        result = InsuranceResult(
            success=False,
            error=InsuranceErrorType.INSUFFICIENT_BALANCE,
            error_message="Insufficient balance"
        )
        assert result.success is False
        assert result.error == InsuranceErrorType.INSUFFICIENT_BALANCE


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
