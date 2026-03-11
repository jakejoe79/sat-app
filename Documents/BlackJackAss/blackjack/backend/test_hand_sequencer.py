"""Unit tests for HandSequencer class"""
import pytest
from hand_sequencer import HandSequencer, HandSequencerError
from split_hands import Hand, Card, HandStatus


# ============================================================================
# FIXTURES
# ============================================================================

@pytest.fixture
def sample_hands():
    """Create sample hands for testing"""
    return [
        Hand(
            hand_id="hand_1",
            cards=[Card(rank="8", suit="H"), Card(rank="5", suit="D")],
            bet=10.0,
            status=HandStatus.ACTIVE,
            split_depth=0,
            is_ace_split=False
        ),
        Hand(
            hand_id="hand_2",
            cards=[Card(rank="8", suit="C"), Card(rank="6", suit="S")],
            bet=10.0,
            status=HandStatus.ACTIVE,
            split_depth=1,
            is_ace_split=False
        ),
        Hand(
            hand_id="hand_3",
            cards=[Card(rank="8", suit="D"), Card(rank="7", suit="H")],
            bet=10.0,
            status=HandStatus.ACTIVE,
            split_depth=1,
            is_ace_split=False
        ),
    ]


@pytest.fixture
def sequencer(sample_hands):
    """Create a HandSequencer with sample hands"""
    return HandSequencer(sample_hands)


# ============================================================================
# INITIALIZATION TESTS
# ============================================================================

def test_sequencer_initialization(sample_hands):
    """Test HandSequencer initializes correctly"""
    sequencer = HandSequencer(sample_hands)
    
    assert sequencer.current_hand_index == 0
    assert len(sequencer.hands) == 3
    assert len(sequencer.hand_completion_status) == 3
    assert all(not status for status in sequencer.hand_completion_status.values())


def test_sequencer_empty_hands_raises_error():
    """Test HandSequencer raises error with empty hands list"""
    with pytest.raises(ValueError, match="Cannot create HandSequencer with empty hands list"):
        HandSequencer([])


# ============================================================================
# GET CURRENT HAND TESTS
# ============================================================================

def test_get_current_hand_initial(sequencer, sample_hands):
    """Test get_current_hand returns first hand initially"""
    current = sequencer.get_current_hand()
    assert current is not None
    assert current.hand_id == "hand_1"
    assert current == sample_hands[0]


def test_get_current_hand_after_advance(sequencer):
    """Test get_current_hand returns correct hand after advance"""
    sequencer.advance_to_next_hand()
    current = sequencer.get_current_hand()
    assert current.hand_id == "hand_2"


def test_get_current_hand_when_all_complete(sequencer):
    """Test get_current_hand returns None when all hands complete"""
    sequencer.advance_to_next_hand()
    sequencer.advance_to_next_hand()
    sequencer.advance_to_next_hand()
    
    current = sequencer.get_current_hand()
    assert current is None


# ============================================================================
# GET CURRENT HAND INDEX TESTS
# ============================================================================

def test_get_current_hand_index_initial(sequencer):
    """Test get_current_hand_index returns 0 initially"""
    assert sequencer.get_current_hand_index() == 0


def test_get_current_hand_index_after_advance(sequencer):
    """Test get_current_hand_index increments after advance"""
    sequencer.advance_to_next_hand()
    assert sequencer.get_current_hand_index() == 1
    
    sequencer.advance_to_next_hand()
    assert sequencer.get_current_hand_index() == 2


def test_get_current_hand_index_when_all_complete(sequencer):
    """Test get_current_hand_index equals hands length when all complete"""
    sequencer.advance_to_next_hand()
    sequencer.advance_to_next_hand()
    sequencer.advance_to_next_hand()
    
    assert sequencer.get_current_hand_index() == 3


# ============================================================================
# ADVANCE TO NEXT HAND TESTS
# ============================================================================

def test_advance_to_next_hand_returns_true(sequencer):
    """Test advance_to_next_hand returns True when more hands exist"""
    result = sequencer.advance_to_next_hand()
    assert result is True


def test_advance_to_next_hand_returns_false_on_last(sequencer):
    """Test advance_to_next_hand returns False when no more hands"""
    sequencer.advance_to_next_hand()  # hand_1 -> hand_2
    sequencer.advance_to_next_hand()  # hand_2 -> hand_3
    result = sequencer.advance_to_next_hand()  # hand_3 -> complete
    
    assert result is False


def test_advance_to_next_hand_marks_complete(sequencer):
    """Test advance_to_next_hand marks current hand as complete"""
    sequencer.advance_to_next_hand()
    
    assert sequencer.hand_completion_status["hand_1"] is True
    assert sequencer.hand_completion_status["hand_2"] is False


def test_advance_to_next_hand_sequence(sequencer):
    """Test advance_to_next_hand follows correct sequence"""
    assert sequencer.get_current_hand().hand_id == "hand_1"
    
    sequencer.advance_to_next_hand()
    assert sequencer.get_current_hand().hand_id == "hand_2"
    
    sequencer.advance_to_next_hand()
    assert sequencer.get_current_hand().hand_id == "hand_3"
    
    sequencer.advance_to_next_hand()
    assert sequencer.get_current_hand() is None


def test_advance_to_next_hand_raises_when_all_complete(sequencer):
    """Test advance_to_next_hand raises error when all hands complete"""
    sequencer.advance_to_next_hand()
    sequencer.advance_to_next_hand()
    sequencer.advance_to_next_hand()
    
    with pytest.raises(ValueError, match="Cannot advance: no current hand"):
        sequencer.advance_to_next_hand()


# ============================================================================
# ALL HANDS COMPLETE TESTS
# ============================================================================

def test_all_hands_complete_initial(sequencer):
    """Test all_hands_complete returns False initially"""
    assert sequencer.all_hands_complete() is False


def test_all_hands_complete_after_one_advance(sequencer):
    """Test all_hands_complete returns False after one advance"""
    sequencer.advance_to_next_hand()
    assert sequencer.all_hands_complete() is False


def test_all_hands_complete_after_all_advance(sequencer):
    """Test all_hands_complete returns True after all hands advanced"""
    sequencer.advance_to_next_hand()
    sequencer.advance_to_next_hand()
    sequencer.advance_to_next_hand()
    
    assert sequencer.all_hands_complete() is True


def test_all_hands_complete_with_manual_mark(sequencer):
    """Test all_hands_complete with manual mark_hand_complete"""
    sequencer.mark_hand_complete("hand_1")
    sequencer.mark_hand_complete("hand_2")
    sequencer.mark_hand_complete("hand_3")
    
    assert sequencer.all_hands_complete() is True


# ============================================================================
# GET HAND STATUS TESTS
# ============================================================================

def test_get_hand_status_initial(sequencer):
    """Test get_hand_status returns False for unplayed hands"""
    assert sequencer.get_hand_status("hand_1") is False
    assert sequencer.get_hand_status("hand_2") is False
    assert sequencer.get_hand_status("hand_3") is False


def test_get_hand_status_after_advance(sequencer):
    """Test get_hand_status returns True for completed hands"""
    sequencer.advance_to_next_hand()
    
    assert sequencer.get_hand_status("hand_1") is True
    assert sequencer.get_hand_status("hand_2") is False


def test_get_hand_status_nonexistent_hand(sequencer):
    """Test get_hand_status returns None for nonexistent hand"""
    assert sequencer.get_hand_status("nonexistent") is None


# ============================================================================
# MARK HAND COMPLETE TESTS
# ============================================================================

def test_mark_hand_complete_success(sequencer):
    """Test mark_hand_complete marks hand as complete"""
    result = sequencer.mark_hand_complete("hand_2")
    
    assert result is True
    assert sequencer.get_hand_status("hand_2") is True


def test_mark_hand_complete_nonexistent_raises_error(sequencer):
    """Test mark_hand_complete raises error for nonexistent hand"""
    with pytest.raises(ValueError, match="Hand not found"):
        sequencer.mark_hand_complete("nonexistent")


def test_mark_hand_complete_multiple_hands(sequencer):
    """Test mark_hand_complete can mark multiple hands"""
    sequencer.mark_hand_complete("hand_1")
    sequencer.mark_hand_complete("hand_3")
    
    assert sequencer.get_hand_status("hand_1") is True
    assert sequencer.get_hand_status("hand_2") is False
    assert sequencer.get_hand_status("hand_3") is True


# ============================================================================
# GET REMAINING HANDS TESTS
# ============================================================================

def test_get_remaining_hands_initial(sequencer, sample_hands):
    """Test get_remaining_hands returns all hands initially"""
    remaining = sequencer.get_remaining_hands()
    
    assert len(remaining) == 3
    assert all(hand in remaining for hand in sample_hands)


def test_get_remaining_hands_after_advance(sequencer):
    """Test get_remaining_hands excludes completed hands"""
    sequencer.advance_to_next_hand()
    remaining = sequencer.get_remaining_hands()
    
    assert len(remaining) == 2
    assert remaining[0].hand_id == "hand_2"
    assert remaining[1].hand_id == "hand_3"


def test_get_remaining_hands_when_all_complete(sequencer):
    """Test get_remaining_hands returns empty list when all complete"""
    sequencer.advance_to_next_hand()
    sequencer.advance_to_next_hand()
    sequencer.advance_to_next_hand()
    
    remaining = sequencer.get_remaining_hands()
    assert len(remaining) == 0


# ============================================================================
# GET COMPLETED HANDS TESTS
# ============================================================================

def test_get_completed_hands_initial(sequencer):
    """Test get_completed_hands returns empty list initially"""
    completed = sequencer.get_completed_hands()
    assert len(completed) == 0


def test_get_completed_hands_after_advance(sequencer):
    """Test get_completed_hands includes completed hands"""
    sequencer.advance_to_next_hand()
    completed = sequencer.get_completed_hands()
    
    assert len(completed) == 1
    assert completed[0].hand_id == "hand_1"


def test_get_completed_hands_when_all_complete(sequencer):
    """Test get_completed_hands returns all hands when complete"""
    sequencer.advance_to_next_hand()
    sequencer.advance_to_next_hand()
    sequencer.advance_to_next_hand()
    
    completed = sequencer.get_completed_hands()
    assert len(completed) == 3


# ============================================================================
# GET HAND BY ID TESTS
# ============================================================================

def test_get_hand_by_id_success(sequencer, sample_hands):
    """Test get_hand_by_id returns correct hand"""
    hand = sequencer.get_hand_by_id("hand_2")
    
    assert hand is not None
    assert hand.hand_id == "hand_2"
    assert hand == sample_hands[1]


def test_get_hand_by_id_nonexistent(sequencer):
    """Test get_hand_by_id returns None for nonexistent hand"""
    hand = sequencer.get_hand_by_id("nonexistent")
    assert hand is None


# ============================================================================
# GET PROGRESS TESTS
# ============================================================================

def test_get_progress_initial(sequencer):
    """Test get_progress returns correct initial state"""
    progress = sequencer.get_progress()
    
    assert progress["current_index"] == 0
    assert progress["total_hands"] == 3
    assert progress["completed_count"] == 0
    assert progress["remaining_count"] == 3
    assert progress["all_complete"] is False
    assert progress["current_hand_id"] == "hand_1"


def test_get_progress_after_advance(sequencer):
    """Test get_progress updates after advance"""
    sequencer.advance_to_next_hand()
    progress = sequencer.get_progress()
    
    assert progress["current_index"] == 1
    assert progress["completed_count"] == 1
    assert progress["remaining_count"] == 2
    assert progress["all_complete"] is False
    assert progress["current_hand_id"] == "hand_2"


def test_get_progress_when_all_complete(sequencer):
    """Test get_progress when all hands complete"""
    sequencer.advance_to_next_hand()
    sequencer.advance_to_next_hand()
    sequencer.advance_to_next_hand()
    
    progress = sequencer.get_progress()
    
    assert progress["current_index"] == 3
    assert progress["completed_count"] == 3
    assert progress["remaining_count"] == 0
    assert progress["all_complete"] is True
    assert progress["current_hand_id"] is None


# ============================================================================
# RESET TESTS
# ============================================================================

def test_reset_returns_to_initial_state(sequencer):
    """Test reset returns sequencer to initial state"""
    sequencer.advance_to_next_hand()
    sequencer.advance_to_next_hand()
    
    sequencer.reset()
    
    assert sequencer.current_hand_index == 0
    assert sequencer.get_current_hand().hand_id == "hand_1"
    assert all(not status for status in sequencer.hand_completion_status.values())


# ============================================================================
# SEQUENTIAL PLAY ORDER TESTS (Property 4)
# ============================================================================

def test_sequential_play_order_left_to_right(sequencer):
    """Property 4: Hands are played left to right"""
    # Verify hands are played in order
    hand_order = []
    
    while sequencer.get_current_hand() is not None:
        hand_order.append(sequencer.get_current_hand().hand_id)
        sequencer.advance_to_next_hand()
    
    assert hand_order == ["hand_1", "hand_2", "hand_3"]


def test_sequential_play_order_with_four_hands():
    """Property 4: Sequential order maintained with 4 hands (max split)"""
    hands = [
        Hand(hand_id=f"hand_{i}", cards=[Card(rank="8", suit="H")], 
             bet=10.0, status=HandStatus.ACTIVE, split_depth=0, is_ace_split=False)
        for i in range(1, 5)
    ]
    sequencer = HandSequencer(hands)
    
    hand_order = []
    while sequencer.get_current_hand() is not None:
        hand_order.append(sequencer.get_current_hand().hand_id)
        sequencer.advance_to_next_hand()
    
    assert hand_order == ["hand_1", "hand_2", "hand_3", "hand_4"]


# ============================================================================
# COMPLETION DETECTION TESTS (Property 5)
# ============================================================================

def test_completion_detection_all_hands_complete(sequencer):
    """Property 5: All hands complete only when all are finished"""
    # Initially not complete
    assert sequencer.all_hands_complete() is False
    
    # After first hand
    sequencer.advance_to_next_hand()
    assert sequencer.all_hands_complete() is False
    
    # After second hand
    sequencer.advance_to_next_hand()
    assert sequencer.all_hands_complete() is False
    
    # After third hand
    sequencer.advance_to_next_hand()
    assert sequencer.all_hands_complete() is True


def test_completion_detection_partial_completion():
    """Property 5: Partial completion doesn't trigger all_hands_complete"""
    hands = [
        Hand(hand_id=f"hand_{i}", cards=[Card(rank="8", suit="H")], 
             bet=10.0, status=HandStatus.ACTIVE, split_depth=0, is_ace_split=False)
        for i in range(1, 6)
    ]
    sequencer = HandSequencer(hands)
    
    # Mark some hands as complete
    sequencer.mark_hand_complete("hand_1")
    sequencer.mark_hand_complete("hand_3")
    
    assert sequencer.all_hands_complete() is False
    
    # Mark remaining hands
    sequencer.mark_hand_complete("hand_2")
    sequencer.mark_hand_complete("hand_4")
    sequencer.mark_hand_complete("hand_5")
    
    assert sequencer.all_hands_complete() is True


def test_completion_detection_with_mixed_operations():
    """Property 5: Completion detection accurate with mixed operations"""
    hands = [
        Hand(hand_id=f"hand_{i}", cards=[Card(rank="8", suit="H")], 
             bet=10.0, status=HandStatus.ACTIVE, split_depth=0, is_ace_split=False)
        for i in range(1, 4)
    ]
    sequencer = HandSequencer(hands)
    
    # Advance through first hand
    sequencer.advance_to_next_hand()
    assert sequencer.all_hands_complete() is False
    
    # Advance through second hand
    sequencer.advance_to_next_hand()
    assert sequencer.all_hands_complete() is False
    
    # Manually mark third hand complete (instead of advancing)
    sequencer.mark_hand_complete("hand_3")
    assert sequencer.all_hands_complete() is True


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
