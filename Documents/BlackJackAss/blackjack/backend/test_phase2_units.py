"""
Unit tests for Phase 2 Split/Double/Surrender support
Tests normalization, rounds counter, split spots, and endpoint invariants
"""
import pytest
from uuid import uuid4
from fastapi.testclient import TestClient
from unittest.mock import AsyncMock, MagicMock, patch

from stats import normalize_hand_event, NormalizedHandEvent, BlackjackStatsAggregator
from models import (
    HandResolvedEvent, ActionEnum, OutcomeEnum, SourceEnum,
    SplitRoundRequest, SplitRoundHandIn
)


# ============================================================================
# FIXTURES
# ============================================================================

@pytest.fixture
def aggregator():
    """Fresh aggregator for each test"""
    return BlackjackStatsAggregator()


@pytest.fixture
def normalize_event():
    """Helper to normalize events"""
    def _normalize(event_dict):
        normalized = normalize_hand_event(event_dict)
        # Convert frozen dataclass to dict for easier assertions
        from dataclasses import asdict
        return asdict(normalized)
    return _normalize


# ============================================================================
# TASK 1.8: Unit tests - normalization + rounds counter
# ============================================================================

class TestNormalizationDefaults:
    """Test Phase 1 event normalization defaults"""
    
    def test_normalization_defaults_split_fields(self, normalize_event):
        """Phase 1 event (no Phase 2 fields) → normalized to splitIndex=0, totalSplitHands=1"""
        event = {
            "ts": 1,
            "rulesId": "6D_H17_DAS_LS_3to2",
            "playerKey": "HARD_12",
            "dealerUpcard": "6",
            "userAction": "HIT",
            "outcome": "WIN",
            "netUnits": 1.0,
            "betUnits": 1.0,
            "source": "manual",
        }
        normalized = normalize_event(event)
        
        assert normalized["split_index"] == 0
        assert normalized["total_split_hands"] == 1
        assert normalized["round_id"] is None
        assert normalized["hand_id"] is None
        assert normalized["origin_player_key"] is None
        assert normalized["origin_decision"] is None
    
    def test_normalization_preserves_phase2_fields(self, normalize_event):
        """Phase 2 event with explicit fields → preserved as-is"""
        event = {
            "ts": 1,
            "rulesId": "6D_H17_DAS_LS_3to2",
            "playerKey": "HARD_16",
            "dealerUpcard": "6",
            "userAction": "STAND",
            "outcome": "LOSS",
            "netUnits": -1.0,
            "betUnits": 1.0,
            "source": "manual",
            "roundId": "round-123",
            "handId": "hand-456",
            "splitIndex": 0,
            "totalSplitHands": 3,
            "originPlayerKey": "PAIR_8",
            "originDecision": "SPLIT",
        }
        normalized = normalize_event(event)
        
        assert normalized["round_id"] == "round-123"
        assert normalized["hand_id"] == "hand-456"
        assert normalized["split_index"] == 0
        assert normalized["total_split_hands"] == 3
        assert normalized["origin_player_key"] == "PAIR_8"
        assert normalized["origin_decision"] == "SPLIT"
    
    def test_normalization_supports_snake_case(self, normalize_event):
        """Normalization supports snake_case keys (from dicts)"""
        event = {
            "ts": 1,
            "rules_id": "6D_H17_DAS_LS_3to2",
            "player_key": "HARD_12",
            "dealer_upcard": "6",
            "user_action": "HIT",
            "outcome": "WIN",
            "net_units": 1.0,
            "bet_units": 1.0,
            "source": "manual",
            "split_index": 1,
            "total_split_hands": 2,
        }
        normalized = normalize_event(event)
        
        assert normalized["player_key"] == "HARD_12"
        assert normalized["split_index"] == 1
        assert normalized["total_split_hands"] == 2


class TestRoundsCounter:
    """Test rounds counter increments correctly"""
    
    def test_rounds_counter_phase1_events(self, aggregator):
        """Ingest 3 Phase 1 events → rounds == 3 (each is its own round)"""
        for i in range(3):
            aggregator.ingest({
                "ts": i + 1,
                "rulesId": "6D_H17_DAS_LS_3to2",
                "playerKey": "HARD_12",
                "dealerUpcard": "6",
                "userAction": "HIT",
                "outcome": "WIN",
                "netUnits": 1.0,
                "betUnits": 1.0,
                "source": "manual",
                # no split fields → defaults to splitIndex=0
            })
        
        snap = aggregator.snapshot()
        assert snap["kpis"]["hands"] == 3
        assert snap["kpis"]["rounds"] == 3
    
    def test_rounds_counter_split_round_counts_once(self, aggregator):
        """Ingest split round (3 hands) → rounds increments by 1 only"""
        base = {
            "ts": 1,
            "rulesId": "6D_H17_DAS_LS_3to2",
            "dealerUpcard": "6",
            "source": "manual",
            "originPlayerKey": "PAIR_8",
            "originDecision": "SPLIT",
            "totalSplitHands": 3,
        }
        
        # index 0 (attribution)
        aggregator.ingest({
            **base,
            "splitIndex": 0,
            "playerKey": "HARD_16",
            "userAction": "STAND",
            "outcome": "LOSS",
            "netUnits": -1.0,
            "betUnits": 1.0,
        })
        
        # index 1
        aggregator.ingest({
            "ts": 1,
            "rulesId": "6D_H17_DAS_LS_3to2",
            "dealerUpcard": "6",
            "source": "manual",
            "splitIndex": 1,
            "totalSplitHands": 3,
            "playerKey": "HARD_11",
            "userAction": "DOUBLE",
            "outcome": "WIN",
            "netUnits": 2.0,
            "betUnits": 2.0,
        })
        
        # index 2
        aggregator.ingest({
            "ts": 1,
            "rulesId": "6D_H17_DAS_LS_3to2",
            "dealerUpcard": "6",
            "source": "manual",
            "splitIndex": 2,
            "totalSplitHands": 3,
            "playerKey": "HARD_18",
            "userAction": "STAND",
            "outcome": "PUSH",
            "netUnits": 0.0,
            "betUnits": 1.0,
        })
        
        snap = aggregator.snapshot()
        assert snap["kpis"]["hands"] == 3
        assert snap["kpis"]["rounds"] == 1
    
    def test_rounds_counter_mixed_phase1_and_split(self, aggregator):
        """Ingest Phase 1 events + split round → rounds counts correctly"""
        # 2 Phase 1 events
        for i in range(2):
            aggregator.ingest({
                "ts": i + 1,
                "rulesId": "6D_H17_DAS_LS_3to2",
                "playerKey": "HARD_12",
                "dealerUpcard": "6",
                "userAction": "HIT",
                "outcome": "WIN",
                "netUnits": 1.0,
                "betUnits": 1.0,
                "source": "manual",
            })
        
        # 1 split round (3 hands)
        for idx in range(3):
            aggregator.ingest({
                "ts": 100,
                "rulesId": "6D_H17_DAS_LS_3to2",
                "dealerUpcard": "6",
                "source": "manual",
                "splitIndex": idx,
                "totalSplitHands": 3,
                "playerKey": f"HAND_{idx}",
                "userAction": "STAND",
                "outcome": "WIN",
                "netUnits": 1.0,
                "betUnits": 1.0,
                "originPlayerKey": "PAIR_8" if idx == 0 else None,
                "originDecision": "SPLIT" if idx == 0 else None,
            })
        
        snap = aggregator.snapshot()
        assert snap["kpis"]["hands"] == 5  # 2 + 3
        assert snap["kpis"]["rounds"] == 3  # 2 + 1


class TestSplitSpots:
    """Test split spots table building"""
    
    def test_split_spots_empty_for_phase1(self, aggregator):
        """Phase 1 events → splitSpots table is empty"""
        aggregator.ingest({
            "ts": 1,
            "rulesId": "6D_H17_DAS_LS_3to2",
            "playerKey": "HARD_12",
            "dealerUpcard": "6",
            "userAction": "HIT",
            "outcome": "WIN",
            "netUnits": 1.0,
            "betUnits": 1.0,
            "source": "manual",
        })
        
        snap = aggregator.snapshot()
        assert snap["tables"]["splitSpots"] == []
    
    def test_split_spots_keyed_by_origin_and_dealer(self, aggregator):
        """Split round → splitSpots keyed by (rulesId, originPlayerKey, dealerUpcard)"""
        # Split round: PAIR_8 vs 6
        for idx in range(2):
            aggregator.ingest({
                "ts": 1,
                "rulesId": "6D_H17_DAS_LS_3to2",
                "dealerUpcard": "6",
                "source": "manual",
                "splitIndex": idx,
                "totalSplitHands": 2,
                "playerKey": f"HAND_{idx}",
                "userAction": "STAND",
                "outcome": "WIN" if idx == 0 else "LOSS",
                "netUnits": 1.0 if idx == 0 else -1.0,
                "betUnits": 1.0,
                "originPlayerKey": "PAIR_8" if idx == 0 else None,
                "originDecision": "SPLIT" if idx == 0 else None,
            })
        
        snap = aggregator.snapshot()
        split_spots = snap["tables"]["splitSpots"]
        
        assert len(split_spots) == 1
        row = split_spots[0]
        assert row["rulesId"] == "6D_H17_DAS_LS_3to2"
        assert row["originPlayerKey"] == "PAIR_8"
        assert row["dealerUpcard"] == "6"
        assert row["hands"] == 1  # count of split rounds at this spot
        assert row["netUnitsTotal"] == 1.0  # net from index 0 only
        assert row["meanNetUnits"] == 1.0
    
    def test_split_spots_accumulates_multiple_rounds(self, aggregator):
        """Multiple split rounds at same spot → stats accumulate"""
        # First split round: PAIR_8 vs 6, net = +1
        for idx in range(2):
            aggregator.ingest({
                "ts": 1,
                "rulesId": "6D_H17_DAS_LS_3to2",
                "dealerUpcard": "6",
                "source": "manual",
                "splitIndex": idx,
                "totalSplitHands": 2,
                "playerKey": f"HAND_A_{idx}",
                "userAction": "STAND",
                "outcome": "WIN",
                "netUnits": 1.0,
                "betUnits": 1.0,
                "originPlayerKey": "PAIR_8" if idx == 0 else None,
                "originDecision": "SPLIT" if idx == 0 else None,
            })
        
        # Second split round: PAIR_8 vs 6, net = -1
        for idx in range(2):
            aggregator.ingest({
                "ts": 2,
                "rulesId": "6D_H17_DAS_LS_3to2",
                "dealerUpcard": "6",
                "source": "manual",
                "splitIndex": idx,
                "totalSplitHands": 2,
                "playerKey": f"HAND_B_{idx}",
                "userAction": "STAND",
                "outcome": "LOSS",
                "netUnits": -1.0,
                "betUnits": 1.0,
                "originPlayerKey": "PAIR_8" if idx == 0 else None,
                "originDecision": "SPLIT" if idx == 0 else None,
            })
        
        snap = aggregator.snapshot()
        split_spots = snap["tables"]["splitSpots"]
        
        assert len(split_spots) == 1
        row = split_spots[0]
        assert row["hands"] == 2  # 2 split rounds at this spot
        assert row["netUnitsTotal"] == 0.0  # +1 + -1
        assert row["meanNetUnits"] == 0.0


class TestSplitActionCounting:
    """Test SPLIT action counting (derived from originDecision)"""
    
    def test_split_counted_once_per_round(self, aggregator):
        """Split round (3 hands) → SPLIT counted once (only on index 0)"""
        for idx in range(3):
            aggregator.ingest({
                "ts": 1,
                "rulesId": "6D_H17_DAS_LS_3to2",
                "dealerUpcard": "6",
                "source": "manual",
                "splitIndex": idx,
                "totalSplitHands": 3,
                "playerKey": f"HAND_{idx}",
                "userAction": "STAND",
                "outcome": "WIN",
                "netUnits": 1.0,
                "betUnits": 1.0,
                "originPlayerKey": "PAIR_8" if idx == 0 else None,
                "originDecision": "SPLIT" if idx == 0 else None,
            })
        
        snap = aggregator.snapshot()
        actions = snap["distributions"]["actions"]
        
        # Find SPLIT in frequencies
        split_freq = next((f for f in actions["frequencies"] if f["key"] == "SPLIT"), None)
        assert split_freq is not None
        assert split_freq["count"] == 1  # counted once, not 3 times
    
    def test_split_not_counted_from_user_action(self, aggregator):
        """SPLIT only counted from originDecision, not from userAction field"""
        # Even if userAction is "SPLIT", it shouldn't be counted if originDecision is not set
        aggregator.ingest({
            "ts": 1,
            "rulesId": "6D_H17_DAS_LS_3to2",
            "playerKey": "HARD_12",
            "dealerUpcard": "6",
            "userAction": "SPLIT",  # userAction is SPLIT
            "outcome": "WIN",
            "netUnits": 1.0,
            "betUnits": 1.0,
            "source": "manual",
            # originDecision is None (not set)
        })
        
        snap = aggregator.snapshot()
        actions = snap["distributions"]["actions"]
        
        # SPLIT should NOT be in the action distribution
        split_freq = next((f for f in actions["frequencies"] if f["key"] == "SPLIT"), None)
        assert split_freq is None


# ============================================================================
# TASK 1.9: Unit tests - split_round endpoint invariants
# ============================================================================

class TestSplitRoundEndpoint:
    """Test split_round endpoint invariants"""
    
    @pytest.fixture
    def app(self):
        """Create FastAPI app for testing"""
        from main import app
        return app
    
    @pytest.fixture
    def client(self, app):
        """FastAPI TestClient"""
        return TestClient(app)
    
    def test_split_round_endpoint_returns_minimal_response(self, client, monkeypatch):
        """Endpoint returns 200 with {success, roundId, handsIngested, ts}"""
        # Mock session to avoid needing real session manager
        class DummySession:
            async def ingest_bulk(self, events):
                self.bulk_events = events
        
        dummy_session = DummySession()
        
        def fake_get_session(session_id: str):
            return dummy_session
        
        # Patch the session manager
        import phase1_api
        monkeypatch.setattr(phase1_api.session_manager, "get_session", fake_get_session)
        
        payload = {
            "rulesId": "6D_H17_DAS_LS_3to2",
            "dealerUpcard": "6",
            "originPlayerKey": "PAIR_8",
            "hands": [
                {"playerKey": "HARD_16", "userAction": "STAND", "outcome": "LOSS", "netUnits": -1, "betUnits": 1},
                {"playerKey": "HARD_11", "userAction": "DOUBLE", "outcome": "WIN", "netUnits": 2, "betUnits": 2},
            ],
        }
        
        resp = client.post("/api/phase1/sessions/test-session/events/split_round", json=payload)
        
        assert resp.status_code == 200
        body = resp.json()
        assert body["success"] is True
        assert "roundId" in body
        assert body["handsIngested"] == 2
        assert "ts" in body
    
    def test_split_round_endpoint_builds_events_correctly(self, client, monkeypatch):
        """Endpoint builds events with correct Phase 2 fields"""
        class DummySession:
            def __init__(self):
                self.bulk_events = None
            
            async def ingest_bulk(self, events):
                self.bulk_events = events
        
        dummy_session = DummySession()
        
        def fake_get_session(session_id: str):
            return dummy_session
        
        import phase1_api
        monkeypatch.setattr(phase1_api.session_manager, "get_session", fake_get_session)
        
        payload = {
            "rulesId": "6D_H17_DAS_LS_3to2",
            "dealerUpcard": "6",
            "originPlayerKey": "PAIR_8",
            "hands": [
                {"playerKey": "HARD_16", "userAction": "STAND", "outcome": "LOSS", "netUnits": -1, "betUnits": 1},
                {"playerKey": "HARD_11", "userAction": "DOUBLE", "outcome": "WIN", "netUnits": 2, "betUnits": 2},
                {"playerKey": "HARD_18", "userAction": "STAND", "outcome": "PUSH", "netUnits": 0, "betUnits": 1},
            ],
        }
        
        resp = client.post("/api/phase1/sessions/test-session/events/split_round", json=payload)
        
        assert resp.status_code == 200
        
        # Check captured events
        events = dummy_session.bulk_events
        assert events is not None
        assert len(events) == 3
        
        # All events should have same roundId
        round_ids = {e["roundId"] for e in events}
        assert len(round_ids) == 1
        
        # Check splitIndex and totalSplitHands
        assert [e["splitIndex"] for e in events] == [0, 1, 2]
        assert all(e["totalSplitHands"] == 3 for e in events)
        
        # Only first event should have originDecision and originPlayerKey
        assert events[0]["originDecision"] == "SPLIT"
        assert events[0]["originPlayerKey"] == "PAIR_8"
        
        assert events[1].get("originDecision") is None
        assert events[1].get("originPlayerKey") is None
        
        assert events[2].get("originDecision") is None
        assert events[2].get("originPlayerKey") is None
    
    def test_split_round_endpoint_rejects_single_hand(self, client, monkeypatch):
        """Endpoint rejects request with < 2 hands"""
        class DummySession:
            async def ingest_bulk(self, events):
                pass
        
        def fake_get_session(session_id: str):
            return DummySession()
        
        import phase1_api
        monkeypatch.setattr(phase1_api.session_manager, "get_session", fake_get_session)
        
        payload = {
            "rulesId": "6D_H17_DAS_LS_3to2",
            "dealerUpcard": "6",
            "originPlayerKey": "PAIR_8",
            "hands": [
                {"playerKey": "HARD_16", "userAction": "STAND", "outcome": "LOSS", "netUnits": -1, "betUnits": 1},
            ],
        }
        
        resp = client.post("/api/phase1/sessions/test-session/events/split_round", json=payload)
        
        # Should fail validation (min_items=2)
        assert resp.status_code == 422
    
    def test_split_round_endpoint_rejects_too_many_hands(self, client, monkeypatch):
        """Endpoint rejects request with > 8 hands"""
        class DummySession:
            async def ingest_bulk(self, events):
                pass
        
        def fake_get_session(session_id: str):
            return DummySession()
        
        import phase1_api
        monkeypatch.setattr(phase1_api.session_manager, "get_session", fake_get_session)
        
        payload = {
            "rulesId": "6D_H17_DAS_LS_3to2",
            "dealerUpcard": "6",
            "originPlayerKey": "PAIR_8",
            "hands": [
                {"playerKey": f"HAND_{i}", "userAction": "STAND", "outcome": "WIN", "netUnits": 1, "betUnits": 1}
                for i in range(9)
            ],
        }
        
        resp = client.post("/api/phase1/sessions/test-session/events/split_round", json=payload)
        
        # Should fail validation (max_items=8)
        assert resp.status_code == 422
    
    def test_split_round_endpoint_404_for_missing_session(self, client, monkeypatch):
        """Endpoint returns 404 if session not found"""
        def fake_get_session(session_id: str):
            return None
        
        import phase1_api
        monkeypatch.setattr(phase1_api.session_manager, "get_session", fake_get_session)
        
        payload = {
            "rulesId": "6D_H17_DAS_LS_3to2",
            "dealerUpcard": "6",
            "originPlayerKey": "PAIR_8",
            "hands": [
                {"playerKey": "HARD_16", "userAction": "STAND", "outcome": "LOSS", "netUnits": -1, "betUnits": 1},
                {"playerKey": "HARD_11", "userAction": "DOUBLE", "outcome": "WIN", "netUnits": 2, "betUnits": 2},
            ],
        }
        
        resp = client.post("/api/phase1/sessions/nonexistent/events/split_round", json=payload)
        
        assert resp.status_code == 404
