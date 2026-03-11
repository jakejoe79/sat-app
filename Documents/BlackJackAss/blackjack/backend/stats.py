"""Streaming stats accumulators for BlackJack"""
import math
from dataclasses import dataclass
from typing import TYPE_CHECKING, Dict, List, Optional, Any, Mapping, Union
from collections import defaultdict

if TYPE_CHECKING:
    from models import HandResolvedEvent
else:
    HandResolvedEvent = Any


@dataclass(frozen=True, slots=True)
class NormalizedHandEvent:
    """Internal normalized representation of a hand event (framework-agnostic)"""
    ts: int
    rules_id: str
    player_key: str
    dealer_upcard: str
    user_action: str
    outcome: str
    net_units: float
    bet_units: float
    recommended_action: Optional[str] = None
    casino_label: Optional[str] = None
    source: Optional[str] = None
    
    # --- Phase 2 fields (optional, additive) ---
    round_id: Optional[str] = None  # UUID: groups all hands from same round
    hand_id: Optional[str] = None  # UUID: identifies this specific subhand
    split_index: int = 0  # 0..(totalSplitHands-1): stable ordering within round
    total_split_hands: int = 1  # Number of final hands in the round
    origin_player_key: Optional[str] = None  # e.g., "PAIR_8" if this round started as a split
    origin_decision: Optional[str] = None  # Set to "SPLIT" when split occurred in this round


def _enum_to_value(x: Any) -> Any:
    """Convert Enum to its value, or return as-is if not an Enum"""
    return getattr(x, "value", x)


def normalize_hand_event(event: Union["HandResolvedEvent", Mapping[str, Any]]) -> NormalizedHandEvent:
    """
    Normalize a hand event from any input format to NormalizedHandEvent.
    
    Supports:
    - Pydantic HandResolvedEvent model
    - Dict with camelCase keys (rulesId, playerKey, etc.)
    - Dict with snake_case keys (rules_id, player_key, etc.)
    - Enum values or string values
    - Phase 2 optional fields (roundId, handId, splitIndex, etc.)
    
    Args:
        event: HandResolvedEvent or dict
    
    Returns:
        NormalizedHandEvent (frozen, immutable)
    
    Raises:
        KeyError: If required fields are missing
    """
    # 1) Convert Pydantic model to dict
    if hasattr(event, "model_dump"):
        d = event.model_dump()
    else:
        d = dict(event)
    
    # 2) Support both camelCase and snake_case keys
    def g(*keys: str, default=None):
        """Get first non-None value from keys (tries camelCase, then snake_case)"""
        for k in keys:
            if k in d and d[k] is not None:
                return d[k]
        return default
    
    ts = g("ts")
    rules_id = g("rulesId", "rules_id")
    player_key = g("playerKey", "player_key")
    dealer_upcard = g("dealerUpcard", "dealer_upcard")
    user_action = _enum_to_value(g("userAction", "user_action"))
    outcome = _enum_to_value(g("outcome"))
    recommended_action = _enum_to_value(g("recommendedAction", "recommended_action", default=None))
    casino_label = g("casinoLabel", "casino_label", default=None)
    source = _enum_to_value(g("source", default=None))
    net_units = g("netUnits", "net_units")
    bet_units = g("betUnits", "bet_units")
    
    # Phase 2 fields (optional)
    round_id = g("roundId", "round_id", default=None)
    hand_id = g("handId", "hand_id", default=None)
    split_index = g("splitIndex", "split_index", default=0)
    total_split_hands = g("totalSplitHands", "total_split_hands", default=1)
    origin_player_key = g("originPlayerKey", "origin_player_key", default=None)
    origin_decision = _enum_to_value(g("originDecision", "origin_decision", default=None))
    
    # 3) Minimal validation (keeps ingest errors readable)
    missing = [
        name for name, val in [
            ("ts", ts),
            ("rules_id", rules_id),
            ("player_key", player_key),
            ("dealer_upcard", dealer_upcard),
            ("user_action", user_action),
            ("outcome", outcome),
            ("net_units", net_units),
            ("bet_units", bet_units),
        ]
        if val is None
    ]
    if missing:
        raise KeyError(f"Missing required event fields: {missing}. Got keys={list(d.keys())}")
    
    return NormalizedHandEvent(
        ts=int(ts),
        rules_id=str(rules_id),
        player_key=str(player_key),
        dealer_upcard=str(dealer_upcard),
        user_action=str(user_action),
        outcome=str(outcome),
        net_units=float(net_units),
        bet_units=float(bet_units),
        recommended_action=str(recommended_action) if recommended_action is not None else None,
        casino_label=str(casino_label) if casino_label is not None else None,
        source=str(source) if source is not None else None,
        # Phase 2 fields
        round_id=str(round_id) if round_id is not None else None,
        hand_id=str(hand_id) if hand_id is not None else None,
        split_index=int(split_index) if split_index is not None else 0,
        total_split_hands=int(total_split_hands) if total_split_hands is not None else 1,
        origin_player_key=str(origin_player_key) if origin_player_key is not None else None,
        origin_decision=str(origin_decision) if origin_decision is not None else None,
    )


class StreamingAccumulator:
    """Welford's algorithm for mean/variance/min/max + sum"""
    
    def __init__(self):
        self.n = 0
        self.mean = 0.0
        self.M2 = 0.0
        self.min = float('inf')
        self.max = float('-inf')
        self.sum = 0.0
    
    def add(self, value: float) -> None:
        """Add a value using Welford's algorithm"""
        self.n += 1
        self.sum += value
        
        delta = value - self.mean
        self.mean += delta / self.n
        delta2 = value - self.mean
        self.M2 += delta * delta2
        
        self.min = min(self.min, value)
        self.max = max(self.max, value)
    
    def get_stats(self) -> dict:
        """Get all computed statistics"""
        variance = self.M2 / (self.n - 1) if self.n > 1 else 0
        std_dev = math.sqrt(variance)
        
        return {
            "count": self.n,
            "sum": round(self.sum, 4),
            "mean": round(self.mean, 4),
            "variance": round(variance, 4),
            "stdDev": round(std_dev, 4),
            "min": round(self.min, 4) if self.n > 0 else None,
            "max": round(self.max, 4) if self.n > 0 else None,
            "range": round(self.max - self.min, 4) if self.n > 0 else None,
        }


class FrequencyCounter:
    """Tracks frequency of categorical values"""
    
    def __init__(self):
        self.n = 0
        self.map: Dict[str, int] = {}
    
    def add(self, key: str) -> None:
        """Add a categorical value"""
        self.n += 1
        self.map[key] = self.map.get(key, 0) + 1
    
    def top_n(self, n: int = 10) -> List[dict]:
        """Return top N most frequent items"""
        sorted_items = sorted(self.map.items(), key=lambda x: x[1], reverse=True)
        return [
            {
                "key": key,
                "count": count,
                "probability": round(count / self.n, 4) if self.n > 0 else 0
            }
            for key, count in sorted_items[:n]
        ]
    
    def probability(self, key: str) -> float:
        """Get probability of a specific key"""
        count = self.map.get(key, 0)
        return count / self.n if self.n > 0 else 0
    
    def get_stats(self) -> dict:
        """Get all frequencies"""
        return {
            "total": self.n,
            "frequencies": self.top_n(len(self.map))
        }


class GroupedStreamingStats:
    """Tracks streaming stats grouped by a key"""
    
    def __init__(self):
        self.groups: Dict[str, StreamingAccumulator] = {}
    
    def add(self, key: str, value: float) -> None:
        """Add value to a group"""
        if key not in self.groups:
            self.groups[key] = StreamingAccumulator()
        self.groups[key].add(value)
    
    def top_by_mean(self, n: int = 10, direction: str = "asc") -> List[dict]:
        """Return top N groups sorted by mean"""
        rows = [
            {
                "key": key,
                "count": acc.get_stats()["count"],
                "mean": acc.get_stats()["mean"],
                "sum": acc.get_stats()["sum"],
                "stdDev": acc.get_stats()["stdDev"],
            }
            for key, acc in self.groups.items()
            if acc.get_stats()["count"] > 0
        ]
        
        rows.sort(key=lambda x: x["mean"], reverse=(direction == "desc"))
        return rows[:n]


class Histogram:
    """Bucketing for continuous numeric values"""
    
    def __init__(self, bucket_size: float = 0.5):
        self.bucket_size = bucket_size
        self.buckets: Dict[float, int] = {}
        self.n = 0
    
    def add(self, value: float) -> None:
        """Add value to histogram"""
        self.n += 1
        # Use floor for predictable bucketing (avoids round() float precision issues)
        bucket_key = math.floor(value / self.bucket_size) * self.bucket_size
        self.buckets[bucket_key] = self.buckets.get(bucket_key, 0) + 1
    
    def get_distribution(self) -> List[dict]:
        """Return sorted buckets with counts and probabilities"""
        sorted_buckets = sorted(self.buckets.items())
        return [
            {
                "bucket": round(bucket, 4),
                "count": count,
                "probability": round(count / self.n, 4) if self.n > 0 else 0
            }
            for bucket, count in sorted_buckets
        ]


class TimeSeries:
    """Tracks time-series data: cumulative bankroll, streaks, drawdowns"""
    
    def __init__(self):
        self.points: List[dict] = []
        self.cumulative = 0.0
        self.streak = 0
        self.max_drawdown = 0.0
        self.peak = 0.0
    
    def add(self, ts: int, net_units: float, outcome: str) -> None:
        """Add a point to the time series"""
        self.cumulative += net_units
        
        # Track streak
        if outcome == "WIN":
            self.streak = max(1, self.streak + 1) if self.streak >= 0 else 1
        elif outcome == "LOSS":
            self.streak = min(-1, self.streak - 1) if self.streak <= 0 else -1
        else:  # PUSH
            self.streak = 0
        
        # Track drawdown
        if self.cumulative > self.peak:
            self.peak = self.cumulative
        drawdown = self.peak - self.cumulative
        if drawdown > self.max_drawdown:
            self.max_drawdown = drawdown
        
        self.points.append({
            "i": len(self.points),
            "ts": ts,
            "cumulative_units": round(self.cumulative, 4),
            "streak": self.streak,
            "drawdown": round(drawdown, 4)
        })
    
    def get_graph(self) -> List[dict]:
        """Return time-series for graphing"""
        return self.points
    
    def get_stats(self) -> dict:
        """Return summary stats"""
        return {
            "final_cumulative": round(self.cumulative, 4),
            "max_drawdown": round(self.max_drawdown, 4),
            "current_streak": self.streak,
            "peak": round(self.peak, 4)
        }


class BlackjackStatsAggregator:
    """Central aggregator for all streaming stats"""
    
    def __init__(self):
        # Numeric streaming stats
        self.net = StreamingAccumulator()
        self.bet = StreamingAccumulator()
        
        # Categorical frequencies
        self.outcomes = FrequencyCounter()
        self.actions = FrequencyCounter()
        self.spots = FrequencyCounter()
        self.mistakes = FrequencyCounter()
        self.sources = FrequencyCounter()  # Track manual vs sim
        
        # Grouped streaming stats
        self.net_by_spot = GroupedStreamingStats()
        self.net_by_rules = GroupedStreamingStats()
        self.net_by_casino = GroupedStreamingStats()
        
        # Time-series tracking
        self.cum_net_series = TimeSeries()
        
        # Histogram for net units distribution
        self.net_histogram = Histogram(bucket_size=0.5)
        
        # Phase 2: Round counter (incremented when splitIndex == 0)
        self.rounds = 0
        
        # Phase 2: Split spots table, keyed by (rulesId, originPlayerKey, dealerUpcard)
        self.split_spots: Dict[tuple, StreamingAccumulator] = defaultdict(StreamingAccumulator)
    
    def ingest(self, event: Union["HandResolvedEvent", Mapping[str, Any]]) -> None:
        """
        Ingest a resolved hand event.
        
        Accepts:
        - HandResolvedEvent (Pydantic model)
        - Dict with camelCase keys (rulesId, playerKey, etc.)
        - Dict with snake_case keys (rules_id, player_key, etc.)
        
        Args:
            event: HandResolvedEvent or dict
        
        Raises:
            ValueError: If event normalization fails
        """
        try:
            ev = normalize_hand_event(event)
        except Exception as e:
            raise ValueError(f"Invalid hand event: {e}") from e
        
        # Phase 2: Count rounds (increment when splitIndex == 0)
        if ev.split_index == 0:
            self.rounds += 1
        
        # Numeric stats
        self.net.add(ev.net_units)
        self.bet.add(ev.bet_units)
        
        # Histogram
        self.net_histogram.add(ev.net_units)
        
        # Categorical stats
        self.outcomes.add(ev.outcome)
        self.actions.add(ev.user_action)
        
        # Phase 2: Derived SPLIT counting (count once per round, only on splitIndex==0)
        if ev.origin_decision == "SPLIT" and ev.split_index == 0:
            self.actions.add("SPLIT")
            
            # Phase 2: Update split spots table (keyed by rulesId, originPlayerKey, dealerUpcard)
            if ev.origin_player_key:
                split_spot_key = (ev.rules_id, ev.origin_player_key, ev.dealer_upcard)
                self.split_spots[split_spot_key].add(ev.net_units)
        
        spot_key = f"{ev.player_key}_vs_{ev.dealer_upcard}"
        self.spots.add(spot_key)
        
        # Track source (manual vs sim)
        if ev.source:
            self.sources.add(ev.source)
        
        # Mistakes (only if we actually have a recommendation)
        if ev.recommended_action and ev.user_action != ev.recommended_action:
            mistake_key = f"{spot_key}: {ev.user_action}!={ev.recommended_action}"
            self.mistakes.add(mistake_key)
        
        # Grouped stats
        self.net_by_spot.add(spot_key, ev.net_units)
        self.net_by_rules.add(ev.rules_id, ev.net_units)
        if ev.casino_label:
            self.net_by_casino.add(ev.casino_label, ev.net_units)
        
        # Time-series
        self.cum_net_series.add(ev.ts, ev.net_units, ev.outcome)
    
    def snapshot(self) -> dict:
        """Get comprehensive stats snapshot"""
        net_stats = self.net.get_stats()
        bet_stats = self.bet.get_stats()
        
        # Phase 2: Build split spots table
        split_spots_rows = []
        for (rules_id, origin_key, dealer), acc in self.split_spots.items():
            stats = acc.get_stats()
            split_spots_rows.append({
                "rulesId": rules_id,
                "originPlayerKey": origin_key,
                "dealerUpcard": dealer,
                "hands": stats["count"],
                "netUnitsTotal": stats["sum"],
                "meanNetUnits": stats["mean"],
                "stdDevNetUnits": stats["stdDev"],
            })
        
        # Sort by mean (worst to best)
        split_spots_rows.sort(key=lambda r: r["meanNetUnits"])
        
        return {
            "kpis": {
                "hands": net_stats["count"],
                "rounds": self.rounds,  # Phase 2: count of unique rounds
                "netUnitsTotal": net_stats["sum"],
                "netUnitsPerHand": net_stats["mean"],
                "stdDevPerHand": net_stats["stdDev"],
                "avgBet": bet_stats["mean"],
            },
            "distributions": {
                "outcomes": self.outcomes.get_stats(),
                "actions": self.actions.get_stats(),
                "sources": self.sources.get_stats(),
                "netUnitsHistogram": self.net_histogram.get_distribution(),
            },
            "tables": {
                "topSpots": self.spots.top_n(10),
                "topMistakes": self.mistakes.top_n(10),
                "splitSpots": split_spots_rows[:50],  # Phase 2: split spots table (capped at 50)
                "worstSpotsByMean": self.net_by_spot.top_by_mean(10, "asc"),
                "bestSpotsByMean": self.net_by_spot.top_by_mean(10, "desc"),
                "worstRulesetsByMean": self.net_by_rules.top_by_mean(10, "asc"),
                "bestRulesetsByMean": self.net_by_rules.top_by_mean(10, "desc"),
                "worstCasinosByMean": self.net_by_casino.top_by_mean(10, "asc"),
                "bestCasinosByMean": self.net_by_casino.top_by_mean(10, "desc"),
            },
            "series": {
                "cumulativeNet": self.cum_net_series.get_graph(),
                "seriesStats": self.cum_net_series.get_stats(),
            }
        }
