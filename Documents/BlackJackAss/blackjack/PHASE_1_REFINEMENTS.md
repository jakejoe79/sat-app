# Phase 1 Refinements: Type Safety & Future-Proofing

## Summary of Changes

### 1. Immutable RulesPreset (Frozen Dataclass)

**Before:**
```python
@dataclass
class RulesPreset:
    rules_id: str
    shoe_model: str = "infinite"  # Mutable, not hashable
```

**After:**
```python
@dataclass(frozen=True, slots=True)
class RulesPreset:
    rules_id: str
    shoe_model: ShoeModel = ShoeModel.INFINITE  # Enum, immutable, hashable
```

**Benefits:**
- ✓ Frozen = immutable (safe for caching)
- ✓ Hashable (can use as dict key or in sets)
- ✓ Slots = memory efficient
- ✓ Type-safe enums instead of strings

### 2. Type-Safe Enums

**ShoeModel:**
```python
class ShoeModel(str, Enum):
    INFINITE = "infinite"
    FINITE = "finite"
```

**SurrenderType:**
```python
class SurrenderType(str, Enum):
    NONE = "none"
    LATE = "late"
    EARLY = "early"
```

**Benefits:**
- ✓ IDE autocomplete
- ✓ Type checking catches errors
- ✓ JSON serializable (str enum)
- ✓ Extensible for future variants

### 3. Clarified Payout Semantics

**netUnits standardization:**
```
Regular win:      +1.0 units
Regular loss:     -1.0 units
Push:             0 units
Blackjack win:    +rules.blackjack_payout * bet_units
                  (e.g., +1.5 for 3:2, +1.2 for 6:5)
Surrender:        -0.5 * bet_units (Phase 2+)
```

**Why this matters:**
- Consistent with stats engine (StreamingAccumulator)
- Matches dashboard reporting (netUnitsPerHand, etc.)
- Simplifies EV calculations (expected value in units)
- Clear semantics for all outcomes

### 4. Future-Proofing Fields (Phase 2+)

Added to RulesPreset with sensible defaults:

```python
double_any_two: bool = True
    # Most tables allow; some restrict to 10-11 only

max_split_hands: int = 4
    # Typical limit; some tables allow 3 or unlimited

resplit_aces: bool = False
    # Can you split aces again after splitting?

hit_split_aces: bool = False
    # Can you hit after splitting aces?

dealer_peeks_for_blackjack: bool = True
    # US-style (peek); EU no-hole-card differs
```

**Why include now?**
- No implementation cost (just defaults)
- Prevents API breaking changes later
- Frontend can display these flags
- Strategy tables can reference them

### 5. API Improvements

**New function:**
```python
def list_rule_presets() -> List[RulesPreset]:
    """Return full preset objects, not just IDs"""
    return list(RULES_PRESETS.values())
```

**Updated endpoints:**
```
GET /api/phase1/rules
    → Returns full preset objects with all fields
    → Frontend can populate dropdowns with flags

GET /api/phase1/rules/{rules_id}
    → Returns all fields (including future-proofing ones)
```

**Example response:**
```json
{
  "rules": [
    {
      "rules_id": "8D_H17_DAS_LS_3to2",
      "num_decks": 8,
      "dealer_hits_soft_17": true,
      "double_after_split": true,
      "blackjack_payout": 1.5,
      "shoe_model": "infinite",
      "surrender_type": "late",
      "double_any_two": true,
      "max_split_hands": 4,
      "resplit_aces": false,
      "hit_split_aces": false,
      "dealer_peeks_for_blackjack": true
    },
    ...
  ]
}
```

### 6. Documentation Improvements

**RulesPreset docstring now includes:**
- Payout semantics (netUnits)
- Frozen/hashable guarantees
- Future-proofing rationale

**settle_hand() docstring now includes:**
- Detailed payout semantics
- Examples for each outcome
- Clarification on bet_units vs net_units

## Migration Notes

### For Existing Code

**Old code:**
```python
rules = get_rules("6D_H17_DAS_LS_3to2")
if rules.late_surrender:  # ❌ Field no longer exists
    ...
```

**New code:**
```python
rules = get_rules("6D_H17_DAS_LS_3to2")
if rules.surrender_type == SurrenderType.LATE:  # ✓ Use enum
    ...
```

**Old code:**
```python
if rules.shoe_model == "infinite":  # ❌ String comparison
    ...
```

**New code:**
```python
if rules.shoe_model == ShoeModel.INFINITE:  # ✓ Enum comparison
    ...
```

### For API Consumers

**Old response:**
```json
{
  "rules_id": "6D_H17_DAS_LS_3to2",
  "shoe_model": "infinite"
}
```

**New response:**
```json
{
  "rules_id": "6D_H17_DAS_LS_3to2",
  "shoe_model": "infinite",
  "surrender_type": "late",
  "double_any_two": true,
  "max_split_hands": 4,
  ...
}
```

Frontend can now display all flags without additional API calls.

## Caching Benefits

**RulesPreset is now hashable:**
```python
# Can use as dict key
cache = {}
rules = get_rules("6D_H17_DAS_LS_3to2")
cache[rules] = some_value  # ✓ Works (frozen dataclass)

# Can use in sets
unique_rules = {rules1, rules2, rules3}  # ✓ Works
```

**EV cache key simplification (future):**
```python
# Before: cache_key = f"{rules.rules_id}|{player_str}|{upcard}|{action}"
# After:
cache_key = (rules, tuple(player_cards), upcard, action)  # ✓ Hashable tuple
```

## Testing Implications

### Unit Tests
- Test enum values (ShoeModel, SurrenderType)
- Test frozen constraint (try to modify, expect error)
- Test hashability (use as dict key)

### Integration Tests
- Verify API returns all fields
- Verify frontend can parse enums
- Verify strategy logic uses new enum fields

### Property-Based Tests
- For any RulesPreset, settlement always returns valid netUnits
- For any RulesPreset, EV cache is consistent
- For any RulesPreset, strategy lookup succeeds

## Next Steps

### Phase 2 (Splits & Doubles)
- Implement split logic in `engine.py`
- Use `max_split_hands`, `resplit_aces`, `hit_split_aces`
- Update strategy tables for split scenarios

### Phase 3 (Finite Shoe)
- Implement shoe tracking in `engine.py`
- Use `shoe_model` enum to switch between infinite/finite
- Update EV calculator for shoe composition

### Phase 4 (Surrender)
- Implement surrender settlement (-0.5 * bet)
- Use `surrender_type` enum to check availability
- Update strategy tables for surrender decisions

### Phase 5 (Dealer Peek)
- Handle no-hole-card variant (EU rules)
- Use `dealer_peeks_for_blackjack` flag
- Adjust settlement logic for insurance/even money

## Backward Compatibility

**Breaking changes:**
- `late_surrender` → `surrender_type` (enum)
- `shoe_model` → `ShoeModel` enum (string → enum)

**Non-breaking additions:**
- New fields with defaults (double_any_two, max_split_hands, etc.)
- New function `list_rule_presets()`
- Enhanced API responses (more fields)

**Migration path:**
1. Update `rules.py` (done)
2. Update `engine.py` to use new enums (done)
3. Update `phase1_api.py` to expose new fields (done)
4. Update frontend to handle new response format
5. Update any strategy/advice code that references old fields

## Summary

✓ Type-safe enums (ShoeModel, SurrenderType)  
✓ Immutable frozen dataclass (hashable, safe for caching)  
✓ Clarified payout semantics (netUnits standardization)  
✓ Future-proofing fields (Phase 2+ ready)  
✓ Enhanced API responses (full preset objects)  
✓ Better documentation (payout semantics, field meanings)  

Ready for Phase 2 (splits/doubles) and Phase 3 (finite shoe).
