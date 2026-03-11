"""Integration tests for hand sequencer with game state management"""
import pytest
from split_hands import Hand, Card, HandStatus
from hand_sequencer import HandSequencer
from phase3_api import (
    create_sequencer, get_sequencer, delete_sequencer,
    GamePhase, GameState
)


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
def session_id():
    """Create a test session ID"""
    return "test_session_123"


# ============================================================================
# SEQUENCER MANAGEMENT TESTS
# ============================================================================

def test_create_sequencer(session_id, sample_hands):
    """Test creating a sequencer"""
    sequencer = create_sequencer(session_id, sample_hands)
    
    assert sequencer is not None
    assert sequencer.get_current_hand().hand_id == "hand_1"
    assert len(sequencer.hands) == 3


def test_get_sequencer(session_id, sample_hands):
    """Test retrieving a sequencer"""
    create_sequencer(session_id, sample_hands)
    sequencer = get_sequencer(session_id)
    
    assert sequencer is not None
    assert sequencer.get_current_hand().hand_id == "hand_1"


def test_get_sequencer_nonexistent():
    """Test retrieving a nonexistent sequencer"""
    sequencer = get_sequencer("nonexistent_session")
    assert sequencer is None


def test_delete_sequencer(session_id, sample_hands):
    """Test deleting a sequencer"""
    create_sequencer(session_id, sample_hands)
    
    # Verify it exists
    assert get_sequencer(session_id) is not None
    
    # Delete it
    result = delete_sequencer(session_id)
    assert result is True
    
    # Verify it's gone
    assert get_sequencer(session_id) is None


def test_delete_sequencer_nonexistent():
    """Test deleting a nonexistent sequencer"""
    result = delete_sequencer("nonexistent_session")
    assert result is False


# ============================================================================
# GAME STATE INTEGRATION TESTS
# ============================================================================

def test_game_state_with_sequencer(session_id, sample_hands):
    """Test game state with hand sequencer"""
    sequencer = create_sequencer(session_id, sample_hands)
    
    game_state = GameState(
        session_id=session_id,
        phase=GamePhase.ACTION,
        hands=sample_hands,
        current_hand_index=sequencer.get_current_hand_index(),
        dealer_cards=[Card(rank="K", suit="H")],
        player_balance=100.0,
        timestamp=1234567890
    )
    
    assert game_state.session_id == session_id
    assert game_state.phase == GamePhase.ACTION
    assert game_state.current_hand_index == 0
    assert len(game_state.hands) == 3


def test_game_phase_transitions(session_id, sample_hands):
    """Test game phase transitions with sequencer"""
    sequencer = create_sequencer(session_id, sample_hands)
    
    # DEAL phase
    game_state = GameState(
        session_id=session_id,
        phase=GamePhase.DEAL,
        hands=sample_hands,
        current_hand_index=0,
        dealer_cards=[],
        player_balance=100.0,
        timestamp=1234567890
    )
    assert game_state.phase == GamePhase.DEAL
    
    # ACTION phase - play first hand
    game_state.phase = GamePhase.ACTION
    assert game_state.phase == GamePhase.ACTION
    
    # Advance to next hand
    sequencer.advance_to_next_hand()
    game_state.current_hand_index = sequencer.get_current_hand_index()
    
    # Continue ACTION phase - play second hand
    assert game_state.phase == GamePhase.ACTION
    
    # Advance to next hand
    sequencer.advance_to_next_hand()
    game_state.current_hand_index = sequencer.get_current_hand_index()
    
    # Continue ACTION phase - play third hand
    assert game_state.phase == GamePhase.ACTION
    
    # Advance to next hand (all complete)
    sequencer.advance_to_next_hand()
    
    # DEALER phase - only after all hands complete
    if sequencer.all_hands_complete():
        game_state.phase = GamePhase.DEALER
    
    assert game_state.phase == GamePhase.DEALER


# ============================================================================
# SEQUENTIAL PLAY WITH GAME STATE TESTS
# ============================================================================

def test_sequential_play_updates_game_state(session_id, sample_hands):
    """Test sequential play updates game state correctly"""
    sequencer = create_sequencer(session_id, sample_hands)
    
    game_state = GameState(
        session_id=session_id,
        phase=GamePhase.ACTION,
        hands=sample_hands,
        current_hand_index=0,
        dealer_cards=[Card(rank="K", suit="H")],
        player_balance=100.0,
        timestamp=1234567890
    )
    
    # Play first hand
    assert game_state.current_hand_index == 0
    current_hand = sequencer.get_current_hand()
    assert current_hand.hand_id == "hand_1"
    
    # Advance to second hand
    sequencer.advance_to_next_hand()
    game_state.current_hand_index = sequencer.get_current_hand_index()
    assert game_state.current_hand_index == 1
    current_hand = sequencer.get_current_hand()
    assert current_hand.hand_id == "hand_2"
    
    # Advance to third hand
    sequencer.advance_to_next_hand()
    game_state.current_hand_index = sequencer.get_current_hand_index()
    assert game_state.current_hand_index == 2
    current_hand = sequencer.get_current_hand()
    assert current_hand.hand_id == "hand_3"
    
    # Advance to dealer turn
    sequencer.advance_to_next_hand()
    assert sequencer.all_hands_complete() is True
    
    # Transition to dealer phase
    if sequencer.all_hands_complete():
        game_state.phase = GamePhase.DEALER
    
    assert game_state.phase == GamePhase.DEALER


def test_dealer_turn_only_after_all_hands_complete(session_id, sample_hands):
    """Test dealer turn only starts after all hands complete"""
    sequencer = create_sequencer(session_id, sample_hands)
    
    game_state = GameState(
        session_id=session_id,
        phase=GamePhase.ACTION,
        hands=sample_hands,
        current_hand_index=0,
        dealer_cards=[Card(rank="K", suit="H")],
        player_balance=100.0,
        timestamp=1234567890
    )
    
    # Play through all hands
    while sequencer.get_current_hand() is not None:
        # Verify we're still in ACTION phase
        assert game_state.phase == GamePhase.ACTION
        sequencer.advance_to_next_hand()
    
    # After all hands complete, transition to DEALER phase
    assert sequencer.all_hands_complete() is True
    game_state.phase = GamePhase.DEALER
    
    assert game_state.phase == GamePhase.DEALER


# ============================================================================
# PERFORMANCE TESTS
# ============================================================================

def test_sequencer_creation_performance(sample_hands):
    """Test sequencer creation completes within performance constraint"""
    import time
    
    start = time.time()
    sequencer = create_sequencer("perf_test", sample_hands)
    elapsed = (time.time() - start) * 1000  # Convert to ms
    
    # Should complete in < 50ms
    assert elapsed < 50, f"Sequencer creation took {elapsed}ms (should be < 50ms)"


def test_advance_hand_performance(session_id, sample_hands):
    """Test advancing hands completes within performance constraint"""
    import time
    
    sequencer = create_sequencer(session_id, sample_hands)
    
    start = time.time()
    for _ in range(len(sample_hands)):
        sequencer.advance_to_next_hand()
    elapsed = (time.time() - start) * 1000  # Convert to ms
    
    # Should complete in < 50ms for all advances
    assert elapsed < 50, f"Advancing all hands took {elapsed}ms (should be < 50ms)"


def test_get_progress_performance(session_id, sample_hands):
    """Test get_progress completes within performance constraint"""
    import time
    
    sequencer = create_sequencer(session_id, sample_hands)
    
    start = time.time()
    for _ in range(100):  # Call 100 times
        sequencer.get_progress()
    elapsed = (time.time() - start) * 1000  # Convert to ms
    
    # Should complete in < 50ms for 100 calls
    assert elapsed < 50, f"100 get_progress calls took {elapsed}ms (should be < 50ms)"


# ============================================================================
# EDGE CASE TESTS
# ============================================================================

def test_single_hand_sequencer(session_id):
    """Test sequencer with single hand"""
    hands = [
        Hand(
            hand_id="hand_1",
            cards=[Card(rank="8", suit="H"), Card(rank="5", suit="D")],
            bet=10.0,
            status=HandStatus.ACTIVE,
            split_depth=0,
            is_ace_split=False
        )
    ]
    
    sequencer = create_sequencer(session_id, hands)
    
    assert sequencer.get_current_hand().hand_id == "hand_1"
    assert sequencer.all_hands_complete() is False
    
    sequencer.advance_to_next_hand()
    
    assert sequencer.all_hands_complete() is True
    assert sequencer.get_current_hand() is None


def test_max_split_hands_sequencer(session_id):
    """Test sequencer with maximum split hands (4)"""
    hands = [
        Hand(
            hand_id=f"hand_{i}",
            cards=[Card(rank="8", suit="H")],
            bet=10.0,
            status=HandStatus.ACTIVE,
            split_depth=i,
            is_ace_split=False
        )
        for i in range(1, 5)
    ]
    
    sequencer = create_sequencer(session_id, hands)
    
    assert len(sequencer.hands) == 4
    
    # Play through all hands
    for i in range(4):
        assert sequencer.get_current_hand().hand_id == f"hand_{i + 1}"
        if i < 3:
            sequencer.advance_to_next_hand()
        else:
            sequencer.advance_to_next_hand()
    
    assert sequencer.all_hands_complete() is True


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
