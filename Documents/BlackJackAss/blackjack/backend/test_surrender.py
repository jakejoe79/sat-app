"""Unit tests for surrender backend logic"""
import pytest
from surrender import (
    SurrenderRequest, SurrenderResult,
    SurrenderErrorType,
    can_surrender, validate_surrender, process_surrender
)


# ============================================================================
# UNIT TESTS: CAN_SURRENDER FUNCTION
# ============================================================================

class TestCanSurrender:
    """Tests for can_surrender function"""
    
    def test_can_surrender_with_two_cards_no_actions(self):
        """Should allow surrender with exactly 2 cards and no previous actions"""
        can_surr, error_type, error_message = can_surrender(2, [])
        assert can_surr is True
        assert error_type is None
        assert error_message is None
    
    def test_cannot_surrender_with_one_card(self):
        """Should not allow surrender with only 1 card"""
        can_surr, error_type, error_message = can_surrender(1, [])
        assert can_surr is False
        assert error_type == SurrenderErrorType.INVALID_CARD_COUNT
        assert error_message is not None
    
    def test_cannot_surrender_with_three_cards(self):
        """Should not allow surrender with 3 cards (after hit)"""
        can_surr, error_type, error_message = can_surrender(3, [])
        assert can_surr is False
        assert error_type == SurrenderErrorType.INVALID_CARD_COUNT
        assert error_message is not None
    
    def test_cannot_surrender_after_hit(self):
        """Should not allow surrender after hit action"""
        can_surr, error_type, error_message = can_surrender(2, ["HIT"])
        assert can_surr is False
        assert error_type == SurrenderErrorType.HAND_ALREADY_ACTED
        assert error_message is not None
    
    def test_cannot_surrender_after_stand(self):
        """Should not allow surrender after stand action"""
        can_surr, error_type, error_message = can_surrender(2, ["STAND"])
        assert can_surr is False
        assert error_type == SurrenderErrorType.HAND_ALREADY_ACTED
    
    def test_cannot_surrender_after_split(self):
        """Should not allow surrender after split action"""
        can_surr, error_type, error_message = can_surrender(2, ["SPLIT"])
        assert can_surr is False
        assert error_type == SurrenderErrorType.HAND_ALREADY_ACTED
    
    def test_cannot_surrender_after_double(self):
        """Should not allow surrender after double action"""
        can_surr, error_type, error_message = can_surrender(2, ["DOUBLE"])
        assert can_surr is False
        assert error_type == SurrenderErrorType.HAND_ALREADY_ACTED
    
    def test_cannot_surrender_after_multiple_actions(self):
        """Should not allow surrender after multiple actions"""
        can_surr, error_type, error_message = can_surrender(2, ["HIT", "HIT"])
        assert can_surr is False
        assert error_type == SurrenderErrorType.HAND_ALREADY_ACTED


# ============================================================================
# UNIT TESTS: VALIDATE_SURRENDER FUNCTION
# ============================================================================

class TestValidateSurrender:
    """Tests for comprehensive validate_surrender function"""
    
    def test_valid_surrender_conditions(self):
        """Should validate surrender with all correct conditions"""
        is_valid, error_type, error_message = validate_surrender(
            hand_id="hand1",
            hand_cards_count=2,
            action_history=[],
            hand_status="active",
            original_bet=100.0
        )
        assert is_valid is True
        assert error_type is None
        assert error_message is None
    
    def test_invalid_surrender_hand_not_active(self):
        """Should reject surrender if hand is not active"""
        is_valid, error_type, error_message = validate_surrender(
            hand_id="hand1",
            hand_cards_count=2,
            action_history=[],
            hand_status="bust",
            original_bet=100.0
        )
        assert is_valid is False
        assert error_type == SurrenderErrorType.INVALID_HAND_STATE
    
    def test_invalid_surrender_zero_bet(self):
        """Should reject surrender with zero bet"""
        is_valid, error_type, error_message = validate_surrender(
            hand_id="hand1",
            hand_cards_count=2,
            action_history=[],
            hand_status="active",
            original_bet=0
        )
        assert is_valid is False
        assert error_type == SurrenderErrorType.INVALID_HAND_STATE
    
    def test_invalid_surrender_negative_bet(self):
        """Should reject surrender with negative bet"""
        is_valid, error_type, error_message = validate_surrender(
            hand_id="hand1",
            hand_cards_count=2,
            action_history=[],
            hand_status="active",
            original_bet=-100.0
        )
        assert is_valid is False
        assert error_type == SurrenderErrorType.INVALID_HAND_STATE
    
    def test_invalid_surrender_wrong_card_count(self):
        """Should reject surrender with wrong card count"""
        is_valid, error_type, error_message = validate_surrender(
            hand_id="hand1",
            hand_cards_count=3,
            action_history=[],
            hand_status="active",
            original_bet=100.0
        )
        assert is_valid is False
        assert error_type == SurrenderErrorType.INVALID_CARD_COUNT
    
    def test_invalid_surrender_after_action(self):
        """Should reject surrender after any action"""
        is_valid, error_type, error_message = validate_surrender(
            hand_id="hand1",
            hand_cards_count=2,
            action_history=["HIT"],
            hand_status="active",
            original_bet=100.0
        )
        assert is_valid is False
        assert error_type == SurrenderErrorType.HAND_ALREADY_ACTED


# ============================================================================
# UNIT TESTS: PROCESS_SURRENDER FUNCTION
# ============================================================================

class TestProcessSurrender:
    """Tests for process_surrender function"""
    
    def test_process_surrender_returns_50_percent(self):
        """Surrender should return exactly 50% of original bet"""
        result = process_surrender(
            hand_id="hand1",
            original_bet=100.0,
            player_balance=1000.0
        )
        assert result.success is True
        assert result.hand_id == "hand1"
        assert result.refund_amount == 50.0  # 50% of 100
        assert result.new_balance == 1050.0  # 1000 + 50
    
    def test_process_surrender_50_percent_calculation(self):
        """Refund should be exactly 50% of original bet"""
        test_cases = [
            (100.0, 50.0),
            (200.0, 100.0),
            (50.0, 25.0),
            (75.0, 37.5),
            (1000.0, 500.0),
        ]
        
        for original_bet, expected_refund in test_cases:
            result = process_surrender(
                hand_id="hand1",
                original_bet=original_bet,
                player_balance=10000.0
            )
            assert result.success is True
            assert result.refund_amount == expected_refund
    
    def test_process_surrender_balance_update(self):
        """Player balance should increase by refund amount"""
        result = process_surrender(
            hand_id="hand1",
            original_bet=100.0,
            player_balance=500.0
        )
        assert result.success is True
        assert result.new_balance == 550.0  # 500 + 50
    
    def test_process_surrender_with_zero_balance(self):
        """Should handle surrender with zero starting balance"""
        result = process_surrender(
            hand_id="hand1",
            original_bet=100.0,
            player_balance=0.0
        )
        assert result.success is True
        assert result.refund_amount == 50.0
        assert result.new_balance == 50.0
    
    def test_process_surrender_with_large_balance(self):
        """Should handle surrender with large balance"""
        result = process_surrender(
            hand_id="hand1",
            original_bet=100.0,
            player_balance=1000000.0
        )
        assert result.success is True
        assert result.refund_amount == 50.0
        assert result.new_balance == 1000050.0
    
    def test_process_surrender_with_small_bet(self):
        """Should handle surrender with very small bet"""
        result = process_surrender(
            hand_id="hand1",
            original_bet=0.01,
            player_balance=1.0
        )
        assert result.success is True
        assert result.refund_amount == 0.005
        assert result.new_balance == 1.005
    
    def test_process_surrender_with_large_bet(self):
        """Should handle surrender with very large bet"""
        result = process_surrender(
            hand_id="hand1",
            original_bet=100000.0,
            player_balance=1000000.0
        )
        assert result.success is True
        assert result.refund_amount == 50000.0
        assert result.new_balance == 1050000.0


# ============================================================================
# UNIT TESTS: SURRENDER MODELS
# ============================================================================

class TestSurrenderModels:
    """Tests for Pydantic models"""
    
    def test_surrender_request_model(self):
        """SurrenderRequest model should serialize correctly"""
        req = SurrenderRequest(
            session_id="session1",
            hand_id="hand1",
            player_balance=1000.0
        )
        assert req.session_id == "session1"
        assert req.hand_id == "hand1"
        assert req.player_balance == 1000.0
        
        # Should be serializable
        req_dict = req.model_dump()
        assert req_dict["session_id"] == "session1"
    
    def test_surrender_result_model_success(self):
        """SurrenderResult model should serialize success case"""
        result = SurrenderResult(
            success=True,
            hand_id="hand1",
            refund_amount=50.0,
            new_balance=1050.0
        )
        assert result.success is True
        assert result.refund_amount == 50.0
        assert result.new_balance == 1050.0
        
        # Should be serializable
        result_dict = result.model_dump()
        assert result_dict["success"] is True
    
    def test_surrender_result_model_error(self):
        """SurrenderResult model should serialize error case"""
        result = SurrenderResult(
            success=False,
            hand_id="hand1",
            error=SurrenderErrorType.NOT_FIRST_ACTION,
            error_message="Cannot surrender after taking other actions"
        )
        assert result.success is False
        assert result.error == SurrenderErrorType.NOT_FIRST_ACTION


# ============================================================================
# UNIT TESTS: EDGE CASES AND BOUNDARY CONDITIONS
# ============================================================================

class TestSurrenderEdgeCases:
    """Tests for edge cases and boundary conditions"""
    
    def test_surrender_multiple_sequential_hands(self):
        """Should handle multiple sequential surrender decisions"""
        # First hand: surrender
        result1 = process_surrender(
            hand_id="hand1",
            original_bet=100.0,
            player_balance=1000.0
        )
        assert result1.new_balance == 1050.0
        
        # Second hand: surrender
        result2 = process_surrender(
            hand_id="hand2",
            original_bet=100.0,
            player_balance=result1.new_balance
        )
        assert result2.new_balance == 1100.0
    
    def test_surrender_with_odd_bet_amounts(self):
        """Should handle odd bet amounts correctly"""
        result = process_surrender(
            hand_id="hand1",
            original_bet=33.33,
            player_balance=1000.0
        )
        assert result.success is True
        assert result.refund_amount == 16.665  # 33.33 * 0.5
        assert result.new_balance == 1016.665
    
    def test_surrender_preserves_hand_id(self):
        """Surrender result should preserve hand ID"""
        hand_id = "unique-hand-id-12345"
        result = process_surrender(
            hand_id=hand_id,
            original_bet=100.0,
            player_balance=1000.0
        )
        assert result.hand_id == hand_id
    
    def test_surrender_timestamp_present(self):
        """Surrender result should include timestamp"""
        result = process_surrender(
            hand_id="hand1",
            original_bet=100.0,
            player_balance=1000.0
        )
        assert result.timestamp is not None
        assert result.timestamp > 0


# ============================================================================
# UNIT TESTS: SURRENDER REQUIREMENTS VALIDATION
# ============================================================================

class TestSurrenderRequirements:
    """Tests validating specific requirements from spec"""
    
    def test_req_sur_01_first_two_cards_only(self):
        """REQ-SUR-01: Surrender available only on first two cards"""
        # Valid: 2 cards
        can_surr, _, _ = can_surrender(2, [])
        assert can_surr is True
        
        # Invalid: 1 card
        can_surr, _, _ = can_surrender(1, [])
        assert can_surr is False
        
        # Invalid: 3+ cards
        can_surr, _, _ = can_surrender(3, [])
        assert can_surr is False
    
    def test_req_sur_02_returns_50_percent(self):
        """REQ-SUR-02: Surrender returns 50% of bet"""
        result = process_surrender("hand1", 100.0, 1000.0)
        assert result.refund_amount == 50.0
        
        result = process_surrender("hand1", 200.0, 1000.0)
        assert result.refund_amount == 100.0
    
    def test_req_sur_03_before_any_action(self):
        """REQ-SUR-03: Surrender only available before any action"""
        # Valid: no actions
        can_surr, _, _ = can_surrender(2, [])
        assert can_surr is True
        
        # Invalid: after hit
        can_surr, _, _ = can_surrender(2, ["HIT"])
        assert can_surr is False
        
        # Invalid: after stand
        can_surr, _, _ = can_surrender(2, ["STAND"])
        assert can_surr is False
        
        # Invalid: after split
        can_surr, _, _ = can_surrender(2, ["SPLIT"])
        assert can_surr is False
        
        # Invalid: after double
        can_surr, _, _ = can_surrender(2, ["DOUBLE"])
        assert can_surr is False
    
    def test_req_sur_04_marks_hand_surrendered(self):
        """REQ-SUR-04: Surrender marks hand as surrendered"""
        # This is handled by the API layer which updates hand status
        # The process_surrender function returns success indicating hand should be marked
        result = process_surrender("hand1", 100.0, 1000.0)
        assert result.success is True
        assert result.hand_id == "hand1"
    
    def test_req_sur_05_removes_from_active_play(self):
        """REQ-SUR-05: Surrender removes hand from active play"""
        # This is handled by the API layer which updates hand status
        # The process_surrender function returns success indicating hand should be removed
        result = process_surrender("hand1", 100.0, 1000.0)
        assert result.success is True


# ============================================================================
# UNIT TESTS: COMPREHENSIVE SCENARIOS
# ============================================================================

class TestSurrenderScenarios:
    """Tests for realistic game scenarios"""
    
    def test_scenario_hard_16_vs_10(self):
        """Scenario: Player has hard 16 vs dealer 10 (classic surrender situation)"""
        # Validate surrender is allowed
        is_valid, _, _ = validate_surrender(
            hand_id="hand1",
            hand_cards_count=2,
            action_history=[],
            hand_status="active",
            original_bet=50.0
        )
        assert is_valid is True
        
        # Process surrender
        result = process_surrender("hand1", 50.0, 500.0)
        assert result.success is True
        assert result.refund_amount == 25.0
        assert result.new_balance == 525.0
    
    def test_scenario_hard_15_vs_10(self):
        """Scenario: Player has hard 15 vs dealer 10 (classic surrender situation)"""
        is_valid, _, _ = validate_surrender(
            hand_id="hand2",
            hand_cards_count=2,
            action_history=[],
            hand_status="active",
            original_bet=100.0
        )
        assert is_valid is True
        
        result = process_surrender("hand2", 100.0, 1000.0)
        assert result.success is True
        assert result.refund_amount == 50.0
        assert result.new_balance == 1050.0
    
    def test_scenario_cannot_surrender_after_hit(self):
        """Scenario: Player tries to surrender after hitting"""
        # After hit, card count is 3, so it fails on card count check
        is_valid, error_type, _ = validate_surrender(
            hand_id="hand3",
            hand_cards_count=3,
            action_history=["HIT"],
            hand_status="active",
            original_bet=50.0
        )
        assert is_valid is False
        assert error_type == SurrenderErrorType.INVALID_CARD_COUNT
        
        # Also test with 2 cards but action history (edge case)
        is_valid, error_type, _ = validate_surrender(
            hand_id="hand3",
            hand_cards_count=2,
            action_history=["HIT"],
            hand_status="active",
            original_bet=50.0
        )
        assert is_valid is False
        assert error_type == SurrenderErrorType.HAND_ALREADY_ACTED


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

