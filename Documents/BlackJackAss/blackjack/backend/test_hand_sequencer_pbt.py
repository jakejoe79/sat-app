"""Property-based tests for HandSequencer using Hypothesis"""
import pytest
from hypothesis import given, strategies as st, assume
from hand_sequencer import HandSequencer
from split_hands import Hand, Card, HandStatus


# ============================================================================
# STRATEGIES
# ============================================================================

def hand_strategy(hand_id_prefix="hand"):
    """Strategy to generate Hand objects"""
    return st.builds(
        Hand,
        hand_id=st.just(hand_id_prefix),
        cards=st.just([Card(rank="8", suit="H")]),
        bet=st.floats(min_value=1.0, max_value=1000.0),
        status=st.just(HandStatus.ACTIVE),
        split_depth=st.integers(min_value=0, max_value=3),
        is_ace_split=st.booleans()
    )


def hands_list_strategy(min_size=1, max_size=4):
    """Strategy to generate lists of Hand objects with unique IDs"""
    return st.lists(
        st.integers(min_value=1, max_value=100),
        min_size=min_size,
        max_size=max_size,
        unique=True
    ).flatmap(
        lambda ids: st.just([
            Hand(
                hand_id=f"hand_{i}",
                cards=[Card(rank="8", suit="H")],
                bet=10.0,
                status=HandStatus.ACTIVE,
                split_depth=0,
                is_ace_split=False
            )
            for i in ids
        ])
    )


# ============================================================================
# PROPERTY 4: SEQUENTIAL PLAY ORDER MAINTAINED
# ============================================================================

@given(hands_list_strategy(min_size=1, max_size=4))
def test_property_4_sequential_play_order_left_to_right(hands):
    """
    Property 4: Sequential play order maintained (hands played left to right)
    
    **Validates: Requirement 1.6**
    
    For any list of hands, when we advance through them sequentially,
    they should be played in the exact order they were provided (left to right).
    """
    sequencer = HandSequencer(hands)
    
    # Collect the order in which hands are played
    play_order = []
    while sequencer.get_current_hand() is not None:
        play_order.append(sequencer.get_current_hand().hand_id)
        sequencer.advance_to_next_hand()
    
    # Verify the play order matches the input order
    expected_order = [hand.hand_id for hand in hands]
    assert play_order == expected_order, \
        f"Play order {play_order} does not match expected order {expected_order}"


@given(hands_list_strategy(min_size=2, max_size=4))
def test_property_4_current_hand_index_increments_sequentially(hands):
    """
    Property 4: Current hand index increments sequentially
    
    **Validates: Requirement 1.6**
    
    For any list of hands, the current hand index should increment by 1
    with each advance_to_next_hand() call.
    """
    sequencer = HandSequencer(hands)
    
    indices = [sequencer.get_current_hand_index()]
    while sequencer.get_current_hand() is not None:
        sequencer.advance_to_next_hand()
        indices.append(sequencer.get_current_hand_index())
    
    # Verify indices increment by 1 each time
    for i in range(len(indices) - 1):
        assert indices[i + 1] == indices[i] + 1, \
            f"Index did not increment sequentially: {indices}"


@given(hands_list_strategy(min_size=1, max_size=4))
def test_property_4_no_hand_skipped(hands):
    """
    Property 4: No hand is skipped during sequential play
    
    **Validates: Requirement 1.6**
    
    For any list of hands, every hand should be visited exactly once
    when advancing through the sequencer.
    """
    sequencer = HandSequencer(hands)
    
    visited_hands = set()
    while sequencer.get_current_hand() is not None:
        visited_hands.add(sequencer.get_current_hand().hand_id)
        sequencer.advance_to_next_hand()
    
    expected_hands = {hand.hand_id for hand in hands}
    assert visited_hands == expected_hands, \
        f"Not all hands were visited. Visited: {visited_hands}, Expected: {expected_hands}"


# ============================================================================
# PROPERTY 5: COMPLETION DETECTION ACCURATE
# ============================================================================

@given(hands_list_strategy(min_size=1, max_size=4))
def test_property_5_all_hands_complete_only_when_all_finished(hands):
    """
    Property 5: Completion detection accurate (all hands complete only when all are finished)
    
    **Validates: Requirement 1.8**
    
    For any list of hands, all_hands_complete() should return False until
    all hands have been advanced through, then return True.
    """
    sequencer = HandSequencer(hands)
    
    # Initially, not all hands should be complete
    assert sequencer.all_hands_complete() is False, \
        "all_hands_complete() should be False initially"
    
    # Advance through all but the last hand
    for _ in range(len(hands) - 1):
        sequencer.advance_to_next_hand()
        assert sequencer.all_hands_complete() is False, \
            "all_hands_complete() should be False before all hands are advanced"
    
    # Advance through the last hand
    sequencer.advance_to_next_hand()
    assert sequencer.all_hands_complete() is True, \
        "all_hands_complete() should be True after all hands are advanced"


@given(hands_list_strategy(min_size=1, max_size=4))
def test_property_5_completion_count_matches_advanced_hands(hands):
    """
    Property 5: Completion count matches number of advanced hands
    
    **Validates: Requirement 1.8**
    
    For any list of hands, the number of completed hands should equal
    the number of times advance_to_next_hand() has been called.
    """
    sequencer = HandSequencer(hands)
    
    for advance_count in range(len(hands)):
        progress = sequencer.get_progress()
        assert progress["completed_count"] == advance_count, \
            f"Completed count {progress['completed_count']} != advance count {advance_count}"
        
        if advance_count < len(hands):
            sequencer.advance_to_next_hand()


@given(hands_list_strategy(min_size=1, max_size=4))
def test_property_5_remaining_hands_count_decreases(hands):
    """
    Property 5: Remaining hands count decreases with each advance
    
    **Validates: Requirement 1.8**
    
    For any list of hands, the remaining hands count should decrease by 1
    with each advance_to_next_hand() call.
    """
    sequencer = HandSequencer(hands)
    
    remaining_counts = [sequencer.get_progress()["remaining_count"]]
    
    while sequencer.get_current_hand() is not None:
        sequencer.advance_to_next_hand()
        remaining_counts.append(sequencer.get_progress()["remaining_count"])
    
    # Verify remaining count decreases by 1 each time
    for i in range(len(remaining_counts) - 1):
        assert remaining_counts[i + 1] == remaining_counts[i] - 1, \
            f"Remaining count did not decrease sequentially: {remaining_counts}"


@given(hands_list_strategy(min_size=1, max_size=4))
def test_property_5_get_hand_status_reflects_completion(hands):
    """
    Property 5: get_hand_status() reflects actual completion status
    
    **Validates: Requirement 1.8**
    
    For any list of hands, get_hand_status() should return False for unplayed hands
    and True for completed hands.
    """
    sequencer = HandSequencer(hands)
    
    # Initially all hands should be incomplete
    for hand in hands:
        assert sequencer.get_hand_status(hand.hand_id) is False, \
            f"Hand {hand.hand_id} should be incomplete initially"
    
    # Advance through hands and verify status updates
    for i, hand in enumerate(hands):
        if i > 0:
            # Previous hands should be complete
            assert sequencer.get_hand_status(hands[i - 1].hand_id) is True, \
                f"Hand {hands[i - 1].hand_id} should be complete"
        
        # Current hand should be incomplete
        assert sequencer.get_hand_status(hand.hand_id) is False, \
            f"Hand {hand.hand_id} should be incomplete"
        
        if i < len(hands) - 1:
            sequencer.advance_to_next_hand()


@given(hands_list_strategy(min_size=1, max_size=4))
def test_property_5_manual_mark_complete_affects_all_hands_complete(hands):
    """
    Property 5: Manually marking hands complete affects all_hands_complete()
    
    **Validates: Requirement 1.8**
    
    For any list of hands, manually marking all hands as complete should
    result in all_hands_complete() returning True.
    """
    sequencer = HandSequencer(hands)
    
    # Mark all hands as complete manually
    for hand in hands:
        sequencer.mark_hand_complete(hand.hand_id)
    
    # all_hands_complete() should now return True
    assert sequencer.all_hands_complete() is True, \
        "all_hands_complete() should be True after manually marking all hands complete"


# ============================================================================
# ADDITIONAL PROPERTIES
# ============================================================================

@given(hands_list_strategy(min_size=1, max_size=4))
def test_property_current_hand_never_none_until_complete(hands):
    """
    Property: get_current_hand() is never None until all hands are complete
    
    For any list of hands, get_current_hand() should return a valid Hand object
    until all_hands_complete() returns True.
    """
    sequencer = HandSequencer(hands)
    
    while not sequencer.all_hands_complete():
        current = sequencer.get_current_hand()
        assert current is not None, \
            "get_current_hand() should not be None while hands remain"
        sequencer.advance_to_next_hand()
    
    # After all hands complete, get_current_hand() should be None
    assert sequencer.get_current_hand() is None, \
        "get_current_hand() should be None after all hands complete"


@given(hands_list_strategy(min_size=1, max_size=4))
def test_property_advance_returns_correct_boolean(hands):
    """
    Property: advance_to_next_hand() returns True iff more hands remain
    
    For any list of hands, advance_to_next_hand() should return True if there
    are more hands to play, and False if all hands are now complete.
    """
    sequencer = HandSequencer(hands)
    
    for i in range(len(hands)):
        result = sequencer.advance_to_next_hand()
        
        if i < len(hands) - 1:
            assert result is True, \
                f"advance_to_next_hand() should return True when more hands remain (iteration {i})"
        else:
            assert result is False, \
                f"advance_to_next_hand() should return False when no more hands remain (iteration {i})"


@given(hands_list_strategy(min_size=1, max_size=4))
def test_property_reset_returns_to_initial_state(hands):
    """
    Property: reset() returns sequencer to initial state
    
    For any list of hands, after calling reset(), the sequencer should be
    in the same state as a newly created sequencer.
    """
    sequencer = HandSequencer(hands)
    
    # Advance through some hands
    for _ in range(min(2, len(hands))):
        sequencer.advance_to_next_hand()
    
    # Reset
    sequencer.reset()
    
    # Verify initial state
    assert sequencer.get_current_hand_index() == 0, \
        "After reset, current_hand_index should be 0"
    assert sequencer.get_current_hand().hand_id == hands[0].hand_id, \
        "After reset, current hand should be first hand"
    assert sequencer.all_hands_complete() is False, \
        "After reset, all_hands_complete() should be False"


@given(hands_list_strategy(min_size=1, max_size=4))
def test_property_get_remaining_hands_count_matches_progress(hands):
    """
    Property: get_remaining_hands() count matches progress remaining_count
    
    For any list of hands, the length of get_remaining_hands() should equal
    the remaining_count in get_progress().
    """
    sequencer = HandSequencer(hands)
    
    while True:
        remaining_hands = sequencer.get_remaining_hands()
        progress = sequencer.get_progress()
        
        assert len(remaining_hands) == progress["remaining_count"], \
            f"Remaining hands count {len(remaining_hands)} != progress remaining_count {progress['remaining_count']}"
        
        if not sequencer.get_current_hand():
            break
        
        sequencer.advance_to_next_hand()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
