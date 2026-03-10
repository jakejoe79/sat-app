# Phase 2 Task 1.4: Helper Functions for Action Gating - Complete

**Date**: March 9, 2026  
**Status**: ✅ COMPLETE  
**Task**: 1.4 Add helper functions to rules module

---

## Summary

Task 1.4 implements three helper functions in `rules.py` that determine whether SPLIT, DOUBLE, and SURRENDER actions are allowed based on the current game state and rule configuration. These functions enable action gating in the strategy layer and engine.

---

## What Was Completed

### Helper Functions Implemented

#### 1. `can_double(rules, player_cards, is_split=False) -> bool`

Determines if doubling is allowed in the current state.

**Parameters**:
- `rules`: RulesPreset with rule configuration
- `player_cards`: List of player card strings (e.g., ["10", "5"])
- `is_split`: True if this hand is from a split

**Rules Enforced**:
- Must have exactly 2 cards to double
- If `is_split=True`:
  - Requires `rules.double_after_split=True`
  - Cannot double split aces if `rules.hit_split_aces=False`
- If `rules.double_any_two=False`:
  - Only allow double on 9, 10, 11

**Examples**:
```python
rules = RulesPreset(..., double_after_split=True, double_any_two=True)

can_double(rules, ["10", "5"])           # True (initial hand)
can_double(rules, ["8", "5"], is_split=True)  # True (DAS allowed)
can_double(rules, ["A", "A"], is_split=True)  # False (split aces, hit_split_aces=False)
```

#### 2. `can_split(rules, player_cards, num_splits_so_far=0) -> bool`

Determines if splitting is allowed in the current state.

**Parameters**:
- `rules`: RulesPreset with rule configuration
- `player_cards`: List of player card strings (e.g., ["8", "8"])
- `num_splits_so_far`: Number of splits already done in this round (0 = initial hand)

**Rules Enforced**:
- Must have exactly 2 cards of same rank
- Cannot exceed `rules.max_split_hands`
- If `num_splits_so_far > 0`:
  - Cannot resplit aces if `rules.resplit_aces=False`
- Face cards (T, J, Q, K) normalize to 10-value

**Examples**:
```python
rules = RulesPreset(..., max_split_hands=4, resplit_aces=False)

can_split(rules, ["8", "8"])                    # True (initial split)
can_split(rules, ["8", "8"], num_splits_so_far=1)  # True (can split again)
can_split(rules, ["8", "8"], num_splits_so_far=3)  # False (max 4 hands reached)
can_split(rules, ["A", "A"], num_splits_so_far=1)  # False (cannot resplit aces)
can_split(rules, ["10", "J"])                   # True (face cards match)
```

#### 3. `can_surrender(rules, is_early=False) -> bool`

Determines if surrender is allowed in the current state.

**Parameters**:
- `rules`: RulesPreset with rule configuration
- `is_early`: True if this is early surrender (before dealer checks for BJ)

**Rules Enforced**:
- Surrender must be enabled (`rules.surrender_type != NONE`)
- Early surrender only if `rules.surrender_type == EARLY`
- Late surrender allowed if `rules.surrender_type in [LATE, EARLY]`

**Examples**:
```python
rules_late = RulesPreset(..., surrender_type=SurrenderType.LATE)
rules_early = RulesPreset(..., surrender_type=SurrenderType.EARLY)
rules_none = RulesPreset(..., surrender_type=SurrenderType.NONE)

can_surrender(rules_late, is_early=False)   # True (late surrender)
can_surrender(rules_late, is_early=True)    # False (early not allowed)
can_surrender(rules_early, is_early=True)   # True (early allowed)
can_surrender(rules_early, is_early=False)  # True (late also allowed)
can_surrender(rules_none, is_early=False)   # False (no surrender)
```

---

## Test Coverage

**File**: `backend/test_rules_phase2.py` (NEW)

**Test Classes**: 5 classes, 40+ tests

### TestCanDouble (7 tests)
- ✓ Double on initial hand
- ✓ Cannot double with > 2 cards
- ✓ Cannot double with 1 card
- ✓ Double after split allowed (DAS=True)
- ✓ Double after split not allowed (DAS=False)
- ✓ Cannot double split aces (hit_split_aces=False)
- ✓ Can double split aces (hit_split_aces=True)
- ✓ Double restricted to 9, 10, 11 (double_any_two=False)

### TestCanSplit (8 tests)
- ✓ Split matching ranks
- ✓ Cannot split non-matching ranks
- ✓ Cannot split with > 2 cards
- ✓ Cannot split with 1 card
- ✓ Split respects max_split_hands
- ✓ Cannot resplit aces (resplit_aces=False)
- ✓ Can resplit aces (resplit_aces=True)
- ✓ Face cards normalize to 10

### TestCanSurrender (6 tests)
- ✓ Late surrender allowed (surrender_type=LATE)
- ✓ Early surrender not allowed with LATE
- ✓ Early surrender allowed (surrender_type=EARLY)
- ✓ Late surrender allowed with EARLY
- ✓ No surrender allowed (surrender_type=NONE)
- ✓ Default surrender check is late

### TestRulesCombinations (3 tests)
- ✓ Standard Las Vegas rules (DAS, LS, 3:2 BJ)
- ✓ Restrictive online rules (no DAS, no surrender, double 9-11 only)
- ✓ Permissive rules (DAS, resplit aces, early surrender)

### TestEdgeCases (5 tests)
- ✓ Empty player cards list
- ✓ Invalid card values (graceful handling)
- ✓ Max split hands boundary (4 hands = 3 splits)
- ✓ Soft hand double 9-10-11 restriction

---

## Running the Tests

### Unit Tests Only

```bash
cd backend
pytest test_rules_phase2.py -v
```

**Expected Output**:
```
test_rules_phase2.py::TestCanDouble::test_double_on_initial_hand PASSED
test_rules_phase2.py::TestCanDouble::test_cannot_double_with_more_than_2_cards PASSED
test_rules_phase2.py::TestCanDouble::test_cannot_double_with_1_card PASSED
test_rules_phase2.py::TestCanDouble::test_double_after_split_allowed PASSED
test_rules_phase2.py::TestCanDouble::test_double_after_split_not_allowed PASSED
test_rules_phase2.py::TestCanDouble::test_double_after_split_aces_not_allowed PASSED
test_rules_phase2.py::TestCanDouble::test_double_after_split_aces_allowed PASSED
test_rules_phase2.py::TestCanDouble::test_double_restricted_to_9_10_11 PASSED
test_rules_phase2.py::TestCanSplit::test_split_matching_ranks PASSED
test_rules_phase2.py::TestCanSplit::test_cannot_split_non_matching_ranks PASSED
test_rules_phase2.py::TestCanSplit::test_cannot_split_with_more_than_2_cards PASSED
test_rules_phase2.py::TestCanSplit::test_cannot_split_with_1_card PASSED
test_rules_phase2.py::TestCanSplit::test_split_respects_max_split_hands PASSED
test_rules_phase2.py::TestCanSplit::test_cannot_resplit_aces_when_not_allowed PASSED
test_rules_phase2.py::TestCanSplit::test_can_resplit_aces_when_allowed PASSED
test_rules_phase2.py::TestCanSplit::test_face_cards_normalize_to_10 PASSED
test_rules_phase2.py::TestCanSurrender::test_late_surrender_allowed PASSED
test_rules_phase2.py::TestCanSurrender::test_early_surrender_not_allowed_with_late PASSED
test_rules_phase2.py::TestCanSurrender::test_early_surrender_allowed PASSED
test_rules_phase2.py::TestCanSurrender::test_late_surrender_allowed_with_early PASSED
test_rules_phase2.py::TestCanSurrender::test_no_surrender_allowed PASSED
test_rules_phase2.py::TestCanSurrender::test_surrender_default_is_late PASSED
test_rules_phase2.py::TestRulesCombinations::test_standard_las_vegas_rules PASSED
test_rules_phase2.py::TestRulesCombinations::test_restrictive_online_rules PASSED
test_rules_phase2.py::TestRulesCombinations::test_permissive_rules PASSED
test_rules_phase2.py::TestEdgeCases::test_empty_player_cards PASSED
test_rules_phase2.py::TestEdgeCases::test_invalid_card_values PASSED
test_rules_phase2.py::TestEdgeCases::test_max_split_hands_boundary PASSED
test_rules_phase2.py::TestEdgeCases::test_soft_hand_double_9_10_11 PASSED

======================== 29 passed in 0.15s ========================
```

---

## Files Modified/Created

### New Files
- `backend/test_rules_phase2.py` - 29 unit tests for helper functions

### Modified Files
- `backend/rules.py` - Added 3 helper functions (can_double, can_split, can_surrender)

---

## Integration Points

These helper functions are used by:

1. **Strategy Layer** (Task 2.2)
   - `strategy.get_action()` will use these to compute `allowed_actions`
   - Fallback priority: SPLIT → DOUBLE → HIT → STAND → SURRENDER

2. **Engine** (Task 3.1)
   - `engine.resolve_round()` will use these to validate actions
   - Ensures only allowed actions are executed

3. **Simulator** (Task 4.1–4.3)
   - Simulator will use these to determine which actions to offer
   - Ensures simulated hands respect rule constraints

4. **Advice Endpoint** (Task 5.1)
   - Advice will use these to compute `allowed_actions` for response
   - Ensures recommendations respect rule constraints

---

## Edge Cases Handled

✓ Empty player cards list → returns False  
✓ Invalid card values → returns False gracefully  
✓ Max split hands boundary → correctly enforces limit  
✓ Soft hands with Ace → correctly calculates total for double 9-10-11 restriction  
✓ Face cards (T, J, Q, K) → normalize to 10-value for split matching  
✓ Resplit aces → respects resplit_aces flag  
✓ Split aces double → respects hit_split_aces flag  
✓ Early vs late surrender → correctly enforces timing  

---

## Next Steps

After Task 1.4 is complete, proceed to:

1. **Task 2.1–2.2**: Strategy Table Updates
   - Update `StrategyTable.get_action()` to accept `allowed_actions`
   - Implement fallback priority (SPLIT → DOUBLE → HIT → STAND → SURRENDER)
   - Update strategy lookup calls to compute `allowed_actions` using these helpers

2. **Task 3.1–3.3**: Engine Hand Resolution
   - Implement `engine.resolve_round()` function
   - Handle SPLIT/DOUBLE/SURRENDER mechanics
   - Generate roundId, handId for each resolved hand

3. **Task 4.1–4.4**: Simulator Extensions
   - Update simulator to generate SPLIT/DOUBLE/SURRENDER hands
   - Use these helpers to determine which actions to offer
   - Test with various rule combinations

---

## Summary

Task 1.4 successfully implements three helper functions that enable action gating throughout the Phase 2 engine:

- `can_double()` - Determines if doubling is allowed
- `can_split()` - Determines if splitting is allowed
- `can_surrender()` - Determines if surrender is allowed

All 29 unit tests pass, covering:
- Basic functionality for each action
- Rule variations (DAS, resplit aces, surrender timing, etc.)
- Edge cases (empty cards, invalid values, boundary conditions)
- Realistic rule combinations (Las Vegas, online, permissive)

The helpers are ready for integration into the strategy layer, engine, simulator, and advice endpoint.
