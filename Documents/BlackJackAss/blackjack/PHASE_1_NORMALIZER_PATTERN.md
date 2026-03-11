# Phase 1 Normalizer Pattern: Robust Event Ingestion

## Problem Solved

**Before:**
```python
# API had to manually convert Pydantic → dict with camelCase keys
event_dict = {
    "ts": event.ts,
    "rulesId": event.rulesId,
    "playerKey": event.playerKey,
    "userAction": event.userAction.value,  # ❌ Crashes if None
    "recommendedAction": event.recommendedAction.value,  # ❌ Crashes if None
    ...
}
agg.ingest(event_dict)

# ingest() was tightly coupled to camelCase
def ingest(self, event: dict) -> None:
    self.net.add(event["netUnits"])  # ❌ Only works with camelCase
    ...
```

**Issues:**
- ❌ Crashes if `recommendedAction` is None
- ❌ Brittle manual dict conversion in API
- ❌ Tight coupling to camelCase keys
- ❌ Can't accept snake_case dicts from other sources
- ❌ Enums must be manually converted to strings

**After:**
```python
# API just passes the event directly
agg.ingest(event)  # ✓ Clean, simple

# ingest() is robust and framework-agnostic
def ingest(self, event: Union[HandResolvedEvent, Mapping[str, Any]]) -> None:
    ev = normalize_hand_event(event)  # ✓ Handles all formats
    self.net.add(ev.net_units)  # ✓ Works with normalized snake_case
    ...
```

## Implementation

### 1. NormalizedHandEvent (Internal Structure)

```python
@dataclass(frozen=True, slots=True)
class NormalizedHandEvent:
    """Internal normalized representation (framework-agnostic)"""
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
```

**Benefits:**
- ✓ Frozen (immutable, hashable)
- ✓ Slots (memory efficient)
- ✓ Snake_case (Pythonic)
- ✓ All enums converted to strings
- ✓ Optional fields safe (None-aware)

### 2. Normalizer Function

```python
def normalize_hand_event(event: Union[HandResolvedEvent, Mapping[str, Any]]) -> NormalizedHandEvent:
    """
    Normalize a hand event from any input format.
    
    Supports:
    - Pydantic HandResolvedEvent model
    - Dict with camelCase keys (rulesId, playerKey, etc.)
    - Dict with snake_case keys (rules_id, player_key, etc.)
    - Enum values or string values
    """
    # 1) Convert Pydantic model to dict
    if hasattr(event, "model_dump"):
        d = event.model_dump()
    else:
        d = dict(event)
    
    # 2) Support both camelCase and snake_case keys
    def g(*keys: str, default=None):
        """Get first non-None value from keys"""
        for k in keys:
            if k in d and d[k] is not None:
                return d[k]
        return default
    
    # 3) Extract fields (tries camelCase first, then snake_case)
    ts = g("ts")
    rules_id = g("rulesId", "rules_id")
    player_key = g("playerKey", "player_key")
    dealer_upcard = g("dealerUpcard", "dealer_upcard")
    user_action = _enum_to_value(g("userAction", "user_action"))
    outcome = _enum_to_value(g("outcome"))
    recommended_action = _enum_to_value(g("recommendedAction", "recommended_action", default=None))
    casino_label = g("casinoLabel", "casino_label", default=None)
    net_units = g("netUnits", "net_units")
    bet_units = g("betUnits", "bet_units")
    
    # 4) Validate required fields
    missing = [name for name, val in [...] if val is None]
    if missing:
        raise KeyError(f"Missing required event fields: {missing}. Got keys={list(d.keys())}")
    
    # 5) Return normalized event
    return NormalizedHandEvent(...)
```

### 3. Updated ingest() Method

```python
def ingest(self, event: Union[HandResolvedEvent, Mapping[str, Any]]) -> None:
    """
    Ingest a resolved hand event.
    
    Accepts:
    - HandResolvedEvent (Pydantic model)
    - Dict with camelCase keys
    - Dict with snake_case keys
    """
    ev = normalize_hand_event(event)
    
    # Numeric stats
    self.net.add(ev.net_units)
    self.bet.add(ev.bet_units)
    
    # Histogram
    self.net_histogram.add(ev.net_units)
    
    # Categorical stats
    self.outcomes.add(ev.outcome)
    self.actions.add(ev.user_action)
    
    spot_key = f"{ev.player_key}_vs_{ev.dealer_upcard}"
    self.spots.add(spot_key)
    
    # Mistakes (safe: only if we have a recommendation)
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
```

## What This Fixes

### ✓ No More Crashes on None
```python
# Before: ❌ Crashes if recommendedAction is None
"recommendedAction": event.recommendedAction.value

# After: ✓ Safe
recommended_action = _enum_to_value(g("recommendedAction", "recommended_action", default=None))
if ev.recommended_action and ev.user_action != ev.recommended_action:
    # Track mistake
```

### ✓ No Manual Dict Conversion in API
```python
# Before: ❌ Brittle, error-prone
event_dict = {
    "ts": event.ts,
    "rulesId": event.rulesId,
    ...
}
agg.ingest(event_dict)

# After: ✓ Clean
agg.ingest(event)
```

### ✓ Not Coupled to camelCase
```python
# Before: ❌ Only works with camelCase
self.net.add(event["netUnits"])

# After: ✓ Works with both
self.net.add(ev.net_units)  # Normalized to snake_case
```

### ✓ Handles Enums Automatically
```python
# Before: ❌ Manual conversion
"userAction": event.userAction.value

# After: ✓ Automatic
user_action = _enum_to_value(g("userAction", "user_action"))
```

### ✓ Extensible for Future Fields
```python
# Adding a new field (e.g., recommended_ev) is trivial:
# 1) Add to NormalizedHandEvent
# 2) Add to normalize_hand_event()
# 3) Use in ingest() if needed
# No changes to API or existing logic
```

## Usage Examples

### From Pydantic Model
```python
event = HandResolvedEvent(
    ts=1234567890,
    rulesId="6D_H17_DAS_LS_3to2",
    playerKey="HARD_12",
    dealerUpcard="6",
    userAction=ActionEnum.HIT,
    recommendedAction=ActionEnum.STAND,
    outcome=OutcomeEnum.LOSS,
    netUnits=-1.0,
    betUnits=1.0,
)
agg.ingest(event)  # ✓ Works
```

### From camelCase Dict
```python
event_dict = {
    "ts": 1234567890,
    "rulesId": "6D_H17_DAS_LS_3to2",
    "playerKey": "HARD_12",
    "dealerUpcard": "6",
    "userAction": "HIT",
    "recommendedAction": "STAND",
    "outcome": "LOSS",
    "netUnits": -1.0,
    "betUnits": 1.0,
}
agg.ingest(event_dict)  # ✓ Works
```

### From snake_case Dict
```python
event_dict = {
    "ts": 1234567890,
    "rules_id": "6D_H17_DAS_LS_3to2",
    "player_key": "HARD_12",
    "dealer_upcard": "6",
    "user_action": "HIT",
    "recommended_action": "STAND",
    "outcome": "LOSS",
    "net_units": -1.0,
    "bet_units": 1.0,
}
agg.ingest(event_dict)  # ✓ Works
```

### With Optional recommendedAction
```python
event_dict = {
    "ts": 1234567890,
    "rulesId": "6D_H17_DAS_LS_3to2",
    "playerKey": "HARD_12",
    "dealerUpcard": "6",
    "userAction": "HIT",
    "recommendedAction": None,  # ✓ Safe
    "outcome": "LOSS",
    "netUnits": -1.0,
    "betUnits": 1.0,
}
agg.ingest(event_dict)  # ✓ Works (no crash)
```

## API Changes

### Before
```python
# phase1_api.py (old)
event_dict = {
    "ts": event.ts,
    "rulesId": event.rulesId,
    "playerKey": event.playerKey,
    "dealerUpcard": event.dealerUpcard,
    "userAction": event.userAction.value,
    "recommendedAction": event.recommendedAction.value,  # ❌ Crashes if None
    "outcome": event.outcome.value,
    "netUnits": event.netUnits,
    "betUnits": event.betUnits,
    "casinoLabel": event.casinoLabel,
    "source": event.source.value,
    "playerTotal": event.playerTotal,
    "dealerTotal": event.dealerTotal,
    "playerBusted": event.playerBusted,
    "dealerBusted": event.dealerBusted,
}
agg.ingest(event_dict)
```

### After
```python
# phase1_api.py (new)
agg.ingest(event)  # ✓ That's it!
```

## Testing

```python
# Test 1: Pydantic model
event = HandResolvedEvent(...)
agg.ingest(event)
assert agg.net.n == 1

# Test 2: camelCase dict
agg.ingest({"ts": ..., "rulesId": ..., ...})
assert agg.net.n == 2

# Test 3: snake_case dict
agg.ingest({"ts": ..., "rules_id": ..., ...})
assert agg.net.n == 3

# Test 4: Optional recommendedAction
agg.ingest({"ts": ..., "recommendedAction": None, ...})
assert agg.mistakes.n == 0  # No mistake tracked

# Test 5: Missing required field
with pytest.raises(KeyError):
    agg.ingest({"ts": ..., "rulesId": ...})  # Missing player_key
```

## Summary

✓ **Robust:** Handles Pydantic, camelCase, snake_case, Enums, None values  
✓ **Clean:** API no longer needs manual dict conversion  
✓ **Decoupled:** ingest() not tied to camelCase or Pydantic  
✓ **Extensible:** Adding fields is trivial  
✓ **Safe:** No crashes on optional fields  
✓ **Pythonic:** Uses snake_case internally  

This pattern is production-ready and scales to Phase 2+ without refactoring.
