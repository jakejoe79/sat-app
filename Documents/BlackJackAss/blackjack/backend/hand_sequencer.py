"""Hand sequencer for sequential hand playing logic in Phase 3"""
from typing import List, Optional, Dict
from enum import Enum
import time

try:
    from .split_hands import Hand, HandStatus
except ImportError:
    from split_hands import Hand, HandStatus


class HandSequencerError(str, Enum):
    """Error types for hand sequencer operations"""
    NO_HANDS = "NO_HANDS"
    INVALID_HAND_INDEX = "INVALID_HAND_INDEX"
    HAND_NOT_FOUND = "HAND_NOT_FOUND"
    INVALID_HAND_STATE = "INVALID_HAND_STATE"


class HandSequencer:
    """
    Manages sequential hand playing for split hands.
    
    Maintains a list of hands with completion status, tracks the current hand index,
    and enforces left-to-right play order. Validates hand state before advancing.
    
    Attributes:
        hands: List of hands to play sequentially
        current_hand_index: Index of the currently active hand (0-based)
        hand_completion_status: Dict mapping hand_id to completion status
    """
    
    def __init__(self, hands: List[Hand]):
        """
        Initialize the hand sequencer with a list of hands.
        
        Args:
            hands: List of Hand objects to play sequentially
        
        Raises:
            ValueError: If hands list is empty
        """
        if not hands:
            raise ValueError("Cannot create HandSequencer with empty hands list")
        
        self.hands = hands
        self.current_hand_index = 0
        self.hand_completion_status: Dict[str, bool] = {
            hand.hand_id: False for hand in hands
        }
        self.created_at = int(time.time() * 1000)
    
    def get_current_hand(self) -> Optional[Hand]:
        """
        Get the currently active hand.
        
        Returns:
            The Hand object at current_hand_index, or None if all hands are complete
        """
        if self.current_hand_index >= len(self.hands):
            return None
        return self.hands[self.current_hand_index]
    
    def get_current_hand_index(self) -> int:
        """
        Get the index of the currently active hand.
        
        Returns:
            Current hand index (0-based), or len(hands) if all hands are complete
        """
        return self.current_hand_index
    
    def advance_to_next_hand(self) -> bool:
        """
        Move to the next unplayed hand.
        
        Marks the current hand as complete and advances the index to the next hand.
        Skips any hands that are already marked as complete (shouldn't happen in normal flow).
        
        Returns:
            True if there is a next hand to play, False if all hands are now complete
        
        Raises:
            ValueError: If current hand is not in valid state for completion
        """
        current_hand = self.get_current_hand()
        
        if current_hand is None:
            raise ValueError("Cannot advance: no current hand (all hands already complete)")
        
        # Mark current hand as complete
        self.hand_completion_status[current_hand.hand_id] = True
        
        # Move to next hand
        self.current_hand_index += 1
        
        # Skip any hands that are already complete (shouldn't happen, but be safe)
        while (self.current_hand_index < len(self.hands) and 
               self.hand_completion_status[self.hands[self.current_hand_index].hand_id]):
            self.current_hand_index += 1
        
        # Return True if there's a next hand, False if all hands are complete
        return self.current_hand_index < len(self.hands)
    
    def all_hands_complete(self) -> bool:
        """
        Check if all hands have been completed.
        
        Returns:
            True if all hands are marked as complete, False otherwise
        """
        return all(self.hand_completion_status.values())
    
    def get_hand_status(self, hand_id: str) -> Optional[bool]:
        """
        Get the completion status of a specific hand.
        
        Args:
            hand_id: The ID of the hand to check
        
        Returns:
            True if hand is complete, False if not complete, None if hand not found
        """
        return self.hand_completion_status.get(hand_id)
    
    def mark_hand_complete(self, hand_id: str) -> bool:
        """
        Mark a specific hand as complete.
        
        Args:
            hand_id: The ID of the hand to mark as complete
        
        Returns:
            True if hand was successfully marked, False if hand not found
        
        Raises:
            ValueError: If hand_id is not in the sequencer
        """
        if hand_id not in self.hand_completion_status:
            raise ValueError(f"Hand not found: {hand_id}")
        
        self.hand_completion_status[hand_id] = True
        return True
    
    def get_remaining_hands(self) -> List[Hand]:
        """
        Get list of hands that haven't been completed yet.
        
        Returns:
            List of Hand objects that are not yet complete
        """
        return [
            hand for hand in self.hands
            if not self.hand_completion_status.get(hand.hand_id, False)
        ]
    
    def get_completed_hands(self) -> List[Hand]:
        """
        Get list of hands that have been completed.
        
        Returns:
            List of Hand objects that are complete
        """
        return [
            hand for hand in self.hands
            if self.hand_completion_status.get(hand.hand_id, False)
        ]
    
    def get_hand_by_id(self, hand_id: str) -> Optional[Hand]:
        """
        Get a hand by its ID.
        
        Args:
            hand_id: The ID of the hand to retrieve
        
        Returns:
            The Hand object if found, None otherwise
        """
        for hand in self.hands:
            if hand.hand_id == hand_id:
                return hand
        return None
    
    def get_progress(self) -> Dict[str, any]:
        """
        Get the current progress of hand sequencing.
        
        Returns:
            Dict with keys:
            - current_index: Current hand index (0-based)
            - total_hands: Total number of hands
            - completed_count: Number of completed hands
            - remaining_count: Number of remaining hands
            - all_complete: Whether all hands are complete
            - current_hand_id: ID of current hand, or None if all complete
        """
        current_hand = self.get_current_hand()
        completed_count = sum(1 for v in self.hand_completion_status.values() if v)
        
        return {
            "current_index": self.current_hand_index,
            "total_hands": len(self.hands),
            "completed_count": completed_count,
            "remaining_count": len(self.hands) - completed_count,
            "all_complete": self.all_hands_complete(),
            "current_hand_id": current_hand.hand_id if current_hand else None
        }
    
    def reset(self) -> None:
        """
        Reset the sequencer to the initial state (first hand active, all incomplete).
        """
        self.current_hand_index = 0
        self.hand_completion_status = {
            hand.hand_id: False for hand in self.hands
        }
