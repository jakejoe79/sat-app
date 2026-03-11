"""Backward compatibility tests: Phase 1 sessions should work with Phase 2 aggregator"""
import pytest
from stats import BlackjackStatsAggregator
from models import ActionEnum, OutcomeEnum, SourceEnum


@pytest.fixture
def aggregator():
    """Fresh aggregator for each test"""
    return BlackjackStatsAggregator()


class TestPhase1BackwardCompat:
    """Verify Phase 1 events work correctly with Phase 2 aggregator"""
    
    def test_phase1_event_rounds_equals_hands(self, aggregator):
        """Phase 1 events: rounds == hands (no splits)"""
        # Phase 1 events have splitIndex=0 and totalSplitHands=1 by default
        for i in range(5):
            aggregator.ingest({
                "ts": 1000 + i,
                "rulesId": "8D_H17_DAS_LS_3to2",
                "playerKey": "HARD_12",
                "dealerUpcard": "6",
                "userAction": "STAND",
                "outcome": "WIN",
                "netUnits": 1.0,
                "betUnits": 1.0,
                "source": "manual",
                # Phase 2 fields default to: splitIndex=0, totalSplitHands=1
            })
        
        snap = aggregator.snapshot()
        assert snap["kpis"]["hands"] == 5
        assert snap["kpis"]["rounds"] == 5  # Phase 1: rounds == hands
    
    def test_phase1_event_split_spots_empty(self, aggregator):
        """Phase 1 events: splitSpots table is empty (no splits)"""
        aggregator.ingest({
            "ts": 1000,
            "rulesId": "8D_H17_DAS_LS_3to2",
            "playerKey": "HARD_12",
            "dealerUpcard": "6",
            "userAction": "STAND",
            "outcome": "WIN",
            "netUnits": 1.0,
            "betUnits": 1.0,
            "source": "manual",
        })
        
        snap = aggregator.snapshot()
        assert snap["tables"]["splitSpots"] == []
    
    def test_phase1_mixed_with_phase2(self, aggregator):
        """Mixed Phase 1 and Phase 2 events in same session"""
        # Phase 1 event (no split)
        aggregator.ingest({
            "ts": 1000,
            "rulesId": "8D_H17_DAS_LS_3to2",
            "playerKey": "HARD_12",
            "dealerUpcard": "6",
            "userAction": "STAND",
            "outcome": "WIN",
            "netUnits": 1.0,
            "betUnits": 1.0,
            "source": "manual",
        })
        
        # Phase 2 events (split round: 2 hands)
        for split_idx in range(2):
            aggregator.ingest({
                "ts": 2000,
                "rulesId": "8D_H17_DAS_LS_3to2",
                "playerKey": "PAIR_8",
                "dealerUpcard": "6",
                "userAction": "STAND",
                "outcome": "WIN",
                "netUnits": 1.0,
                "betUnits": 1.0,
                "source": "sim",
                # Phase 2 fields
                "roundId": "round-1",
                "handId": f"hand-{split_idx}",
                "splitIndex": split_idx,
                "totalSplitHands": 2,
                "originPlayerKey": "PAIR_8" if split_idx == 0 else None,
                "originDecision": "SPLIT" if split_idx == 0 else None,
            })
        
        snap = aggregator.snapshot()
        # 1 Phase 1 hand + 2 Phase 2 hands = 3 total hands
        assert snap["kpis"]["hands"] == 3
        # 1 Phase 1 round + 1 Phase 2 round = 2 total rounds
        assert snap["kpis"]["rounds"] == 2
        # splitSpots should have 1 entry (from the split round)
        assert len(snap["tables"]["splitSpots"]) == 1
