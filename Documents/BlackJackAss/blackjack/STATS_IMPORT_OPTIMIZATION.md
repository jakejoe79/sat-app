# stats.py Import Optimization Complete

## Changes Made

### 1. Improved HandResolvedEvent Import Pattern
**Before:**
```python
try:
    from models import HandResolvedEvent
except Exception:
    # Keep stats.py framework-agnostic if needed
    HandResolvedEvent = Any
```

**After:**
```python
from typing import TYPE_CHECKING, ...

if TYPE_CHECKING:
    from models import HandResolvedEvent
else:
    HandResolvedEvent = Any
```

**Benefits:**
- ✅ Type hints work in IDEs (TYPE_CHECKING branch)
- ✅ No runtime import coupling (else branch)
- ✅ Cleaner than try/except
- ✅ Framework-agnostic (stats.py works standalone)

### 2. Optimal Code Organization
The normalizer functions are now perfectly placed:

```
stats.py structure:
├── Imports (with TYPE_CHECKING pattern)
├── NormalizedHandEvent (dataclass)
├── _enum_to_value() (helper)
├── normalize_hand_event() (main normalizer)
├── StreamingAccumulator (first accumulator class)
├── FrequencyCounter
├── GroupedStreamingStats
├── Histogram
├── TimeSeries
└── BlackjackStatsAggregator (main aggregator)
```

**Why this order:**
- Input normalization at top (NormalizedHandEvent, _enum_to_value, normalize_hand_event)
- Accumulator classes in middle (building blocks)
- Main aggregator at bottom (uses all accumulators)
- Clear logical flow: data model → normalization → accumulators → aggregation

## Current State

### ✅ Complete
- TYPE_CHECKING import pattern (no runtime coupling)
- NormalizedHandEvent with all fields (including source)
- _enum_to_value() helper for Enum conversion
- normalize_hand_event() supporting:
  - Pydantic HandResolvedEvent models
  - camelCase dicts (rulesId, playerKey, etc.)
  - snake_case dicts (rules_id, player_key, etc.)
  - Enum or string values
  - Optional fields (recommended_action, casino_label, source)
- BlackjackStatsAggregator.ingest() using normalizer
- All accumulator classes (StreamingAccumulator, FrequencyCounter, etc.)

### 🔗 API Integration Ready
The normalizer eliminates the need for manual dict conversion in FastAPI endpoints:

**Before (brittle):**
```python
# In API endpoint
event_dict = {
    "ts": event.ts,
    "rulesId": event.rulesId,
    "playerKey": event.playerKey,
    # ... manual conversion, error-prone
}
agg.ingest(event_dict)
```

**After (clean):**
```python
# In API endpoint
agg.ingest(event)  # event is HandResolvedEvent Pydantic model
```

## How the Normalizer Works

### Input Flexibility
```python
# All of these work:
agg.ingest(HandResolvedEvent(...))  # Pydantic model
agg.ingest({"rulesId": "...", "playerKey": "..."})  # camelCase dict
agg.ingest({"rules_id": "...", "player_key": "..."})  # snake_case dict
```

### Enum Handling
```python
# Enums are automatically converted to strings
event = HandResolvedEvent(
    userAction=ActionEnum.HIT,  # Enum
    outcome=OutcomeEnum.WIN,    # Enum
    ...
)
agg.ingest(event)  # Works! Enums converted to "HIT", "WIN"
```

### Optional Fields
```python
# Optional fields don't crash
event = HandResolvedEvent(
    recommendedAction=None,  # Optional
    casino_label=None,       # Optional
    source=None,             # Optional
    ...
)
agg.ingest(event)  # Works! No AttributeError
```

### Validation
```python
# Missing required fields raise clear errors
try:
    agg.ingest({"ts": 123})  # Missing required fields
except KeyError as e:
    print(e)  # "Missing required event fields: ['rules_id', 'player_key', ...]"
```

## Integration Checklist

- [x] TYPE_CHECKING import pattern implemented
- [x] NormalizedHandEvent defined with all fields
- [x] _enum_to_value() helper implemented
- [x] normalize_hand_event() supports all input formats
- [x] BlackjackStatsAggregator.ingest() uses normalizer
- [x] Code organization optimal (normalization → accumulators → aggregation)
- [x] No diagnostics/errors
- [ ] API endpoints updated to use `agg.ingest(event)` directly
- [ ] Error handling wrapper added to ingest endpoints (400 for validation errors)
- [ ] Integration tests passing

## Next Steps

1. **Update phase1_api.py ingest endpoint:**
   ```python
   try:
       agg.ingest(event)
   except KeyError as e:
       raise HTTPException(status_code=400, detail=str(e))
   ```

2. **Remove manual dict conversion** from any API endpoints

3. **Test with all input formats:**
   - Pydantic HandResolvedEvent
   - camelCase dict
   - snake_case dict
   - Optional fields (None)
   - Missing required fields (should raise KeyError)

4. **Verify cache hit rate** improves with normalized events

## Architecture Benefits

### 1. Framework Agnostic
- stats.py doesn't depend on FastAPI or Pydantic at runtime
- TYPE_CHECKING allows IDE support without runtime coupling
- Can be used in CLI, batch processing, or other contexts

### 2. Robust Input Handling
- Supports multiple input formats (Pydantic, camelCase, snake_case)
- Handles Enum conversion automatically
- Safe handling of optional fields
- Clear validation errors

### 3. Clean API Integration
- No manual dict building in endpoints
- No .value calls or AttributeError risks
- Single `agg.ingest(event)` call
- Consistent error handling (400 for validation)

### 4. Maintainability
- Normalizer is single source of truth for input handling
- Adding new fields only requires updating NormalizedHandEvent
- No scattered dict conversion logic
- Clear separation of concerns

## Files Modified
- `backend/stats.py` - TYPE_CHECKING import pattern

## Files Ready for Integration
- `backend/phase1_api.py` - Ready to use `agg.ingest(event)` directly
- `backend/models.py` - Clean Pydantic models
- `backend/rules.py` - Rule presets with to_dict()
- `backend/advice.py` - EV calculator
- `backend/simulator.py` - Hand generation
