"""
Property-based and unit tests for split hands functionality

Tests validate:
- Property 1: Split preserves bet amount (each split hand receives bet equal to original)
- Property 2: Ace splits are restricted (cannot resplit and get only 1 card)
- Property 3: Resplit limit enforced (cannot create more than 4 hands from splits)
"""
import pytest
from uuid import uuid4
from split_hands import (
    Card, Hand, HandStatus, SplitRequest, SplitResponse,
    SplitErrorType, handle_split, validate_split_conditions,
    _is_pair, _is_ace_pair, _normalize_rank
)


# ============================================================================
# FIXTURES
# ============================================================================

@pytest.fixture
def pair_hand():
    """Create a pair hand (8s)"""
    return Hand(
        hand_id=str(uuid4()),
        cards=[
            Card(rank="8", suit="H"),
            Card(rank="8", suit="D")
        ],
        bet=10.0,
        status=HandStatus.ACTIVE,
        split_depth=0,
        is_ace_split=False
    )


@pytest.fixture
def ace_pair_hand():
    """Create an Ace pair hand"""
    return Hand(
        hand_id=str(uuid4()),
        cards=[
            Card(rank="A", suit="H"),
            Card(rank="A", suit="D")
        ],
        bet=10.0,
        status=HandStatus.ACTIVE,
        split_depth=0,
        is_ace_split=False
    )


@pytest.fixture
def non_pair_hand():
    """Create a non-pair hand"""
    return Hand(
        hand_id=str(uuid4()),
        cards=[
            Card(rank="8", suit="H"),
            Card(rank="9", suit="D")
        ],
        bet=10.0,
        status=HandStatus.ACTIVE,
        split_depth=0,
        is_ace_split=False
    )


# ============================================================================
# UNIT TESTS: Rank Normalization
# ============================================================================

class TestRankNormalization:
    """Test card rank normalization"""
    
    def test_normalize_face_cards_to_10(self):
        """Face cards (J, Q, K) normalize to 10"""
        assert _normalize_rank("J") == "10"
        assert _normalize_rank("Q") == "10"
        assert _normalize_rank("K") == "10"
    
    def test_normalize_number_cards_unchanged(self):
        """Number cards remain unchanged"""
        assert _normalize_rank("2") == "2"
        assert _normalize_rank("5") == "5"
        assert _normalize_rank("9") == "9"
    
    def test_normalize_ace_unchanged(self):
        """Ace remains unchanged"""
        assert _normalize_rank("A") == "A"
    
    def test_normalize_ten_unchanged(self):
        """10 remains unchanged"""
        assert _normalize_rank("10") == "10"


# ============================================================================
# UNIT TESTS: Pair Detection
# ============================================================================

class TestPairDetection:
    """Test pair detection logic"""
    
    def test_is_pair_with_matching_ranks(self):
        """Two cards with same rank form a pair"""
        cards = [Card(rank="8", suit="H"), Card(rank="8", suit="D")]
        assert _is_pair(cards) is True
    
    def test_is_pair_with_face_cards(self):
        """Face cards with same rank form a pair"""
        cards = [Card(rank="K", suit="H"), Card(rank="Q", suit="D")]
        assert _is_pair(cards) is True  # Both normalize to 10
    
    def test_is_pair_with_aces(self):
        """Two Aces form a pair"""
        cards = [Card(rank="A", suit="H"), Card(rank="A", suit="D")]
        assert _is_pair(cards) is True
    
    def test_is_not_pair_with_different_ranks(self):
        """Two cards with different ranks don't form a pair"""
        cards = [Card(rank="8", suit="H"), Card(rank="9", suit="D")]
        assert _is_pair(cards) is False
    
    def test_is_not_pair_with_single_card(self):
        """Single card is not a pair"""
        cards = [Card(rank="8", suit="H")]
        assert _is_pair(cards) is False
    
    def test_is_not_pair_with_three_cards(self):
        """Three cards don't form a pair"""
        cards = [
            Card(rank="8", suit="H"),
            Card(rank="8", suit="D"),
            Card(rank="8", suit="C")
        ]
        assert _is_pair(cards) is False
    
    def test_is_ace_pair_with_aces(self):
        """Two Aces are detected as ace pair"""
        cards = [Card(rank="A", suit="H"), Card(rank="A", suit="D")]
        assert _is_ace_pair(cards) is True
    
    def test_is_ace_pair_with_non_aces(self):
        """Non-Aces are not detected as ace pair"""
        cards = [Card(rank="8", suit="H"), Card(rank="8", suit="D")]
        assert _is_ace_pair(cards) is False


# ============================================================================
# UNIT TESTS: Split Validation
# ============================================================================

class TestSplitValidation:
    """Test split validation logic"""
    
    def test_validate_pair_hand_succeeds(self, pair_hand):
        """Valid pair hand passes validation"""
        is_valid, error_type, error_msg = validate_split_conditions(
            pair_hand, player_balance=100.0
        )
        assert is_valid is True
        assert error_type is None
        assert error_msg is None
    
    def test_validate_non_pair_fails(self, non_pair_hand):
        """Non-pair hand fails validation"""
        is_valid, error_type, error_msg = validate_split_conditions(
            non_pair_hand, player_balance=100.0
        )
        assert is_valid is False
        assert error_type == SplitErrorType.NOT_A_PAIR
        assert "Cannot split non-pair" in error_msg
    
    def test_validate_split_limit_exceeded(self, pair_hand):
        """Hand at max split depth fails validation"""
        pair_hand.split_depth = 3  # Already split 3 times
        is_valid, error_type, error_msg = validate_split_conditions(
            pair_hand, player_balance=100.0, max_splits=3
        )
        assert is_valid is False
        assert error_type == SplitErrorType.SPLIT_LIMIT_EXCEEDED
    
    def test_validate_ace_resplit_not_allowed(self, ace_pair_hand):
        """Ace resplit fails when not allowed"""
        ace_pair_hand.split_depth = 1  # Already split once
        ace_pair_hand.is_ace_split = True  # Mark as ace split
        is_valid, error_type, error_msg = validate_split_conditions(
            ace_pair_hand, player_balance=100.0, allow_resplit_aces=False
        )
        assert is_valid is False
        assert error_type == SplitErrorType.ACE_RESPLIT_NOT_ALLOWED
    
    def test_validate_ace_resplit_allowed(self, ace_pair_hand):
        """Ace resplit succeeds when allowed"""
        ace_pair_hand.split_depth = 1  # Already split once
        is_valid, error_type, error_msg = validate_split_conditions(
            ace_pair_hand, player_balance=100.0, allow_resplit_aces=True
        )
        assert is_valid is True
        assert error_type is None
    
    def test_validate_insufficient_balance(self, pair_hand):
        """Insufficient balance fails validation"""
        pair_hand.bet = 50.0
        is_valid, error_type, error_msg = validate_split_conditions(
            pair_hand, player_balance=25.0  # Less than bet
        )
        assert is_valid is False
        assert error_type == SplitErrorType.INSUFFICIENT_BALANCE
    
    def test_validate_invalid_hand_status(self, pair_hand):
        """Hand with invalid status fails validation"""
        pair_hand.status = HandStatus.BUST
        is_valid, error_type, error_msg = validate_split_conditions(
            pair_hand, player_balance=100.0
        )
        assert is_valid is False
        assert error_type == SplitErrorType.INVALID_HAND_STATE


# ============================================================================
# PROPERTY-BASED TESTS
# ============================================================================

class TestSplitHandsProperties:
    """Property-based tests for split hands functionality
    
    **Validates: Requirements 1.3, 1.4, 1.5**
    """
    
    def test_property_1_split_preserves_bet_amount(self, pair_hand):
        """
        Property 1: Split preserves bet amount
        Each split hand receives bet equal to original
        
        **Validates: Requirement 1.5**
        """
        original_bet = pair_hand.bet
        player_balance = 100.0
        
        response = handle_split(
            hand=pair_hand,
            new_hand_id_1=str(uuid4()),
            new_hand_id_2=str(uuid4()),
            player_balance=player_balance
        )
        
        assert response.success is True
        assert len(response.split_hands) == 2
        
        # Both split hands should have the same bet as original
        assert response.split_hands[0].bet == original_bet
        assert response.split_hands[1].bet == original_bet
        
        # New balance should be original minus one bet (for second hand)
        assert response.new_balance == player_balance - original_bet
    
    def test_property_1_with_various_bet_amounts(self):
        """Property 1 holds for various bet amounts"""
        bet_amounts = [1.0, 5.0, 10.0, 25.0, 50.0, 100.0]
        
        for bet in bet_amounts:
            hand = Hand(
                hand_id=str(uuid4()),
                cards=[Card(rank="8", suit="H"), Card(rank="8", suit="D")],
                bet=bet,
                status=HandStatus.ACTIVE,
                split_depth=0,
                is_ace_split=False
            )
            
            response = handle_split(
                hand=hand,
                new_hand_id_1=str(uuid4()),
                new_hand_id_2=str(uuid4()),
                player_balance=1000.0
            )
            
            assert response.success is True
            assert response.split_hands[0].bet == bet
            assert response.split_hands[1].bet == bet
    
    def test_property_2_ace_splits_restricted(self, ace_pair_hand):
        """
        Property 2: Ace splits are restricted
        Ace splits cannot resplit and get only 1 card
        
        **Validates: Requirement 1.3**
        """
        # First split should succeed
        response = handle_split(
            hand=ace_pair_hand,
            new_hand_id_1=str(uuid4()),
            new_hand_id_2=str(uuid4()),
            player_balance=100.0,
            allow_resplit_aces=False
        )
        
        assert response.success is True
        assert response.split_hands[0].is_ace_split is True
        assert response.split_hands[1].is_ace_split is True
        
        # Each split hand should have exactly 1 card
        assert len(response.split_hands[0].cards) == 1
        assert len(response.split_hands[1].cards) == 1
        
        # Resplit should fail
        resplit_response = handle_split(
            hand=response.split_hands[0],
            new_hand_id_1=str(uuid4()),
            new_hand_id_2=str(uuid4()),
            player_balance=response.new_balance,
            allow_resplit_aces=False
        )
        
        assert resplit_response.success is False
        assert resplit_response.error == SplitErrorType.ACE_RESPLIT_NOT_ALLOWED
    
    def test_property_3_resplit_limit_enforced(self):
        """
        Property 3: Resplit limit enforced
        Cannot create more than 4 hands from splits (max 3 splits)
        
        **Validates: Requirement 1.4**
        """
        # Create a hand that has been split 3 times already
        hand = Hand(
            hand_id=str(uuid4()),
            cards=[Card(rank="8", suit="H"), Card(rank="8", suit="D")],
            bet=10.0,
            status=HandStatus.ACTIVE,
            split_depth=3,  # Already split 3 times
            is_ace_split=False
        )
        
        # Attempting to split again should fail
        response = handle_split(
            hand=hand,
            new_hand_id_1=str(uuid4()),
            new_hand_id_2=str(uuid4()),
            player_balance=100.0,
            max_splits=3
        )
        
        assert response.success is False
        assert response.error == SplitErrorType.SPLIT_LIMIT_EXCEEDED
    
    def test_property_3_split_progression(self):
        """Property 3: Verify split progression up to limit"""
        # Create a hand that has been split 3 times already (at the limit)
        hand = Hand(
            hand_id=str(uuid4()),
            cards=[Card(rank="8", suit="H"), Card(rank="8", suit="D")],
            bet=10.0,
            status=HandStatus.ACTIVE,
            split_depth=3,  # Already at max splits
            is_ace_split=False
        )
        
        # Attempting to split again should fail
        response = handle_split(
            hand=hand,
            new_hand_id_1=str(uuid4()),
            new_hand_id_2=str(uuid4()),
            player_balance=1000.0,
            max_splits=3
        )
        
        assert response.success is False
        assert response.error == SplitErrorType.SPLIT_LIMIT_EXCEEDED
        
        # Verify that hands with split_depth < 3 can still be split
        hand2 = Hand(
            hand_id=str(uuid4()),
            cards=[Card(rank="8", suit="H"), Card(rank="8", suit="D")],
            bet=10.0,
            status=HandStatus.ACTIVE,
            split_depth=2,  # One below max
            is_ace_split=False
        )
        
        response2 = handle_split(
            hand=hand2,
            new_hand_id_1=str(uuid4()),
            new_hand_id_2=str(uuid4()),
            player_balance=1000.0,
            max_splits=3
        )
        
        assert response2.success is True
        assert response2.split_hands[0].split_depth == 3


# ============================================================================
# INTEGRATION TESTS
# ============================================================================

class TestSplitHandsIntegration:
    """Integration tests for split hands workflow"""
    
    def test_split_workflow_complete(self, pair_hand):
        """Test complete split workflow"""
        player_balance = 100.0
        
        # Initial split
        response = handle_split(
            hand=pair_hand,
            new_hand_id_1=str(uuid4()),
            new_hand_id_2=str(uuid4()),
            player_balance=player_balance
        )
        
        assert response.success is True
        assert response.new_balance == player_balance - pair_hand.bet
        assert len(response.split_hands) == 2
        
        # Verify both hands are playable
        for split_hand in response.split_hands:
            assert split_hand.status == HandStatus.ACTIVE
            assert len(split_hand.cards) == 1
            assert split_hand.bet == pair_hand.bet
    
    def test_split_with_face_cards(self):
        """Test split with face cards (normalize to 10)"""
        hand = Hand(
            hand_id=str(uuid4()),
            cards=[Card(rank="K", suit="H"), Card(rank="Q", suit="D")],
            bet=10.0,
            status=HandStatus.ACTIVE,
            split_depth=0,
            is_ace_split=False
        )
        
        response = handle_split(
            hand=hand,
            new_hand_id_1=str(uuid4()),
            new_hand_id_2=str(uuid4()),
            player_balance=100.0
        )
        
        assert response.success is True
        assert response.split_hands[0].cards[0].rank == "K"
        assert response.split_hands[1].cards[0].rank == "Q"
    
    def test_split_error_response_structure(self, non_pair_hand):
        """Test error response has correct structure"""
        response = handle_split(
            hand=non_pair_hand,
            new_hand_id_1=str(uuid4()),
            new_hand_id_2=str(uuid4()),
            player_balance=100.0
        )
        
        assert response.success is False
        assert response.error is not None
        assert response.error_message is not None
        assert response.split_hands is None
        assert response.new_balance is None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
