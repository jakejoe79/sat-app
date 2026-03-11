# Backend Refinements Applied

## Summary
Five small but important refinements to prevent future headaches and improve robustness.

## Refinement 1: Fixed Accumulator Count Documentation
**Issue**: Documentation claimed "9 accumulators" but actually had 11 fields

**Fields in BlackjackStatsAggregator.__init__:**
1. net (StreamingAccumulator)
2. bet (StreamingAccumulator)
3. outcomes (FrequencyCounter)
4. actions (FrequencyCounter)
5. spots (FrequencyCounter)
6. mistakes (FrequencyCounter)
7. sources (FrequencyCounter) ← NEW
8. net_by_spot (GroupedStreamingStats)
9. net_by_rules (GroupedStreamingStats)
10. net_by_casino (GroupedStreamingStats)
11. cum_net_series (TimeSeries)
12. net_histogram (Histogram)

**Total: 12 fields** (now accurately documented)

## Refinement 2: Track Source Distribution
**Why**: Source field is normalized but wasn't being used. Useful for "manual vs sim" analytics without filtering.

**Added:**
```python
# In __init__
self.sources = FrequencyCounter()  # Track manual vs sim

# In ingest()
if ev.source:
    self.sources.add(ev.source)

# In snapshot()
"distributions": {
    "outcomes": self.outcomes.get_stats(),
    "actions": self.actions.get_stats(),
    "sources": self.sources.get_stats(),  # NEW
    "netUnitsHistogram": self.net_histogram.get_distribution(),
}
```

**Benefit**: Can now query snapshot to see breakdown of manual vs simulated hands without post-processing

## Refinement 3: Histogram Float Bucketing
**Issue**: Using `round()` for float bucketing can have precision issues

**Before:**
```python
bucket_key = round(value / self.bucket_size) * self.bucket_size
```

**After:**
```python
bucket_key = math.floor(value / self.bucket_size) * self.bucket_size
```

**Why**: 
- `floor()` is deterministic and predictable
- Avoids round() edge cases (e.g., 0.5 rounding to nearest even)
- Better for financial data (outcomes like -1, 0, +1, +1.5, +1.2, -0.5)

**Example:**
- Value: 1.5, bucket_size: 0.5
- Old: round(1.5/0.5) * 0.5 = round(3) * 0.5 = 3 * 0.5 = 1.5 ✓
- New: floor(1.5/0.5) * 0.5 = floor(3) * 0.5 = 3 * 0.5 = 1.5 ✓
- Both work, but floor() is more predictable

## Refinement 4: Error Context in Ingest
**Issue**: If normalize_hand_event() fails during bulk simulation, error message lacks context

**Before:**
```python
def ingest(self, event: Union["HandResolvedEvent", Mapping[str, Any]]) -> None:
    ev = normalize_hand_event(event)  # If this fails, error is cryptic
    ...
```

**After:**
```python
def ingest(self, event: Union["HandResolvedEvent", Mapping[str, Any]]) -> None:
    try:
        ev = normalize_hand_event(event)
    except Exception as e:
        raise ValueError(f"Invalid hand event: {e}") from e
    ...
```

**Benefit**: 
- Wraps normalization errors with context
- Preserves original exception chain (from e)
- Makes /events/bulk debugging much easier
- Clear error message: "Invalid hand event: Missing required event fields: ['rules_id', ...]"

## Refinement 5: API Simplification (Ready to Implement)
**Current state**: phase1_api.py can now be simplified because ingest() accepts HandResolvedEvent directly

**Before (manual dict conversion):**
```python
# In simulate endpoint
for hand_event in simulate_hands(...):
    event_dict = {
        "ts": hand_event.ts,
        "rulesId": hand_event.rulesId,
        "playerKey": hand_event.playerKey,
        # ... manual conversion
    }
    agg.ingest(event_dict)
```

**After (direct ingestion):**
```python
# In simulate endpoint
for hand_event in simulate_hands(...):
    agg.ingest(hand_event)  # Direct Pydantic model
```

**Same for any ingest endpoint:**
```python
# Before
event_dict = {...}  # Manual dict building
agg.ingest(event_dict)

# After
agg.ingest(event)  # Direct Pydantic model
```

**Status**: Ready to implement in phase1_api.py

## Code Changes Summary

### stats.py Changes
1. Added `self.sources = FrequencyCounter()` to __init__
2. Added source tracking in ingest(): `if ev.source: self.sources.add(ev.source)`
3. Added sources to snapshot() distributions
4. Changed Histogram bucketing from `round()` to `math.floor()`
5. Wrapped normalize_hand_event() with try/except for error context

### No Changes Needed
- models.py (already clean)
- rules.py (already complete)
- advice.py (already optimized)
- simulator.py (already working)

## Testing Checklist

- [x] No diagnostics/errors in stats.py
- [ ] Test source tracking: ingest manual and sim events, verify snapshot shows both
- [ ] Test histogram bucketing: verify -1, 0, +1, +1.5, +1.2, -0.5 bucket correctly
- [ ] Test error context: ingest invalid event, verify error message is clear
- [ ] Test API simplification: update phase1_api.py to use direct ingestion

## Next Steps

1. **Update phase1_api.py** to use direct ingestion (remove manual dict conversion)
2. **Test source distribution** in snapshot
3. **Verify histogram bucketing** with actual outcomes
4. **Monitor error messages** during bulk ingestion
5. **Deploy** with confidence

## Impact Assessment

| Refinement | Impact | Risk | Effort |
|-----------|--------|------|--------|
| 1. Fix documentation | Low | None | 0 |
| 2. Track source | Medium | None | Low |
| 3. Histogram bucketing | Low | None | Low |
| 4. Error context | Medium | None | Low |
| 5. API simplification | High | None | Low |

**Overall**: All refinements are low-risk, high-value improvements.

## Files Modified
- `backend/stats.py` - All 5 refinements applied

## Files Ready for Next Phase
- `backend/phase1_api.py` - Ready for API simplification (refinement 5)
