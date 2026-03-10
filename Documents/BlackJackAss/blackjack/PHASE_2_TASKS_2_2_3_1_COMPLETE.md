# Phase 2 Tasks 2.2 & 3.1: Strategy Gating + Engine Resolution - Complete

**Date**: March 9, 2026  
**Status**: ✅ COMPLETE  
**Tasks**: 2.2 (Strategy Table Updates) + 3.1 (Engine Hand Resolution)

---

## Summary

Tasks 2.2 and 3.1 implement the core Phase 2 engine logic:

1. **Task 2.2**: Strategy layer with deterministic action gating
   - Added `Action` enum to `rules.py`
   - Added `allowed_actions()` function as single source of truth for legality
   - Updated `StrategyTable.get_action_with_gating()` with fallback priority
   - Comprehensive tests for action legality and fallback behavior

2. **Task 3.1**: Engine hand resolution with splits/doubles/surrenders
   - Added `ResolvedHand` dataclass for immutable hand representation
   - Implemented `resolve_round()` function with action tape semantics
   - Handles SPLIT (creates multiple hands), DOUBLE (2x bet, 1 card), SURRENDER (-0.5x bet)
   - Comprehensive tests for all scenarios

---

## Task 2.2: Strategy Layer (Deterministic Action Gating)

### Changes to `backend/rules.py`

**Added Action enum**:
```python
class Action(Enum):
    """Player actions in blackjack"""
    HIT = auto()
    STAND = auto()
    DOUBLE = auto()
    SPLIT = auto()
    SURRENDER = auto()
```

**Added allowed_actions() function**:
```python
def allowed_actions(rules: RulesPreset, state: HandState) -> FrozenSet[Action]:
    """
    Compute legal actions for current state.
    
    Single source of truth for action legality. Returns frozenset so it's
    hashable and immutable (safe for caching).
    """
    actions: set[Action] = {Action.HIT, Action.STAND}
    
    if can_double(rules, state):
        actions.add(Action.DOUBLE)
    if can_split(rules, state):
        actions.add(Action.SPLIT)
    if can_surrender(rules, state):
        actions.add(Action.SURRENDER)
    
    return frozenset(actions)
```

**Fixed can_surrender() logic**:
- Early surrender only allowed BEFORE dealer checks (not after)
- Late surrender only allowed AFTER dealer checks (not before)
- Corrected the conditional logic to enforce this distinction

### Changes to `backend/strategy.py`

**Added fallback priority constant**:
```python
FALLBACK_PRIORITY: tuple[Action, ...] = (
    Action.SPLIT,
    Action.DOUBLE,
    Action.HIT,
    Action.STAND,
    Action.SURRENDER,
)
```

**Added get_action_with_gating() method**:
```python
def get_action_with_gating(
    self, player_key: str, dealer_upcard: str, allowed: FrozenSet[Action]
) -> Action:
    """
    Look up recommended action and apply fallback if illegal.
    
    This is the Phase 2 entry point: strategy never re-checks legality.
    If the preferred action isn't in allowed_actions, fall back deterministically.
    """
    # Look up preferred action from table
    preferred_str = self.get_action(player_key, dealer_upcard)
    
    # Convert string to Action enum
    if preferred_str:
        try:
            preferred = Action[preferred_str]
        except KeyError:
            preferred = None
    else:
        preferred = None
    
    # If preferred action is legal, use it
    if preferred and preferred in allowed:
        return preferred
    
    # Otherwise, fall back to first legal action in priority order
    for action in FALLBACK_PRIORITY:
        if action in allowed:
            return action
    
    # Should be unreachable since HIT/STAND are always legal
    raise RuntimeError(...)
```

### Tests Added (test_rules_phase2.py)

**TestAllowedActions** (10 tests):
- ✓ HIT/STAND always included
- ✓ SPLIT allowed/disallowed based on cap
- ✓ DOUBLE allowed/disallowed based on DAS
- ✓ Early surrender before/after check
- ✓ Late surrender before/after check

**TestStrategyFallback** (4 tests):
- ✓ Fallback SPLIT → DOUBLE
- ✓ Fallback DOUBLE → HIT
- ✓ Fallback respects priority order
- ✓ Never returns illegal action

---

## Task 3.1: Engine Hand Resolution

### Changes to `backend/engine.py`

**Added ResolvedHand dataclass**:
```python
@dataclass(slots=True)
class ResolvedHand:
    """
    Immutable representation of a resolved hand (after all actions).
    
    Used internally by resolve_round() and converted to HandResolvedEvent
    for ingestion into the stats aggregator.
    """
    round_id: str  # UUID shared by all hands in a round
    hand_id: str  # UUID unique to this hand
    split_index: int  # 0 for first hand, 1 for second, etc.
    total_split_hands: int  # Total number of hands in this round
    
    player_cards: List[str]  # Final cards after all actions
    final_action: str  # "HIT", "STAND", "DOUBLE", "SURRENDER", "BUST"
    outcome: str  # "WIN", "LOSS", "PUSH", "BJ"
    net_units: float  # Profit/loss in units
    bet_units: float  # Bet amount for this hand
    
    is_split_hand: bool  # True if this hand came from a split
    split_depth: int  # 0=original, 1=post-split, 2=post-resplit, etc.
```

**Implemented resolve_round() function**:
```python
def resolve_round(
    initial_player_cards: List[str],
    dealer_upcard: str,
    dealer_hole_card: str,
    actions: List[str],
    bet_units: float,
    rules: RulesPreset,
    draw_fn: Optional[Callable[[], str]] = None,
) -> List[ResolvedHand]:
    """
    Resolve a complete round (including splits/doubles/surrenders).
    
    This is the core Phase 2 engine function. It processes a sequence of actions
    on an initial hand, handling splits, doubles, and surrenders, and returns
    a list of resolved hands (one per final subhand).
    """
```

**Key features**:
- Action tape semantics: actions consumed in order as decisions are made
- Deterministic: validates each action against `allowed_actions()`
- Handles SPLIT: creates two new hands, processes independently
- Handles DOUBLE: doubles bet, draws exactly 1 card, terminates
- Handles SURRENDER: sets net = -0.5 * bet, terminates immediately
- Tracks split_depth for resplit rules
- Generates unique round_id (shared by all hands) and hand_id (per hand)
- Sets split_index and total_split_hands after all hands resolved

**Action processing flow**:
1. Initialize round with round_id
2. Determine dealer_checked_blackjack (for early/late surrender)
3. Queue initial hand
4. For each pending hand:
   - Build HandState
   - Compute allowed_actions
   - Get next action from tape
   - Validate action is legal
   - Apply action:
     - HIT: draw card, check bust, continue
     - STAND: terminate
     - DOUBLE: 2x bet, draw 1 card, terminate
     - SURRENDER: net = -0.5 * bet, terminate
     - SPLIT: create 2 new hands, add to queue
5. Settle each resolved hand
6. Set total_split_hands for all hands

### Tests Added (test_engine_phase2.py)

**TestResolveRoundBasic** (2 tests):
- ✓ Simple HIT/STAND sequence
- ✓ Hand that busts

**TestResolveRoundDouble** (2 tests):
- ✓ Bet doubled on DOUBLE
- ✓ Exactly 1 card drawn on DOUBLE

**TestResolveRoundSplit** (5 tests):
- ✓ SPLIT creates 2 hands
- ✓ Each hand gets equal bet
- ✓ All hands share round_id
- ✓ Each hand has unique hand_id
- ✓ Subhands have is_split_hand=True

**TestResolveRoundSurrender** (2 tests):
- ✓ SURRENDER: net_units = -0.5 * bet_units
- ✓ SURRENDER: outcome is "SURRENDER"

**TestResolveRoundIllegalAction** (3 tests):
- ✓ Illegal action raises ValueError
- ✓ Unknown action raises ValueError
- ✓ Exhausted action sequence raises RuntimeError

**TestResolveRoundComplexScenarios** (2 tests):
- ✓ SPLIT then DOUBLE on one subhand
- ✓ SPLIT then multiple HITs on each subhand

**TestResolveRoundEdgeCases** (2 tests):
- ✓ Initial blackjack (21 on 2 cards)
- ✓ split_depth tracking on resplit

**Total**: 18 tests, all passing

---

## Integration Points

### Strategy Layer Integration

The strategy layer now uses `allowed_actions()` to gate recommendations:

```python
# In simulator, advice, or any strategy lookup:
state = HandState(...)
allowed = allowed_actions(rules, state)
action = strategy.get_action_with_gating(player_key, dealer_upcard, allowed)
```

**Key invariant**: Strategy never re-checks legality. If an action isn't in `allowed`, it must not be returned.

### Engine Integration

The engine uses `resolve_round()` to process action sequences:

```python
# In simulator or API layer:
hands = resolve_round(
    initial_player_cards=["8", "8"],
    dealer_upcard="6",
    dealer_hole_card="K",
    actions=["SPLIT", "STAND", "STAND"],
    bet_units=1.0,
    rules=rules,
    draw_fn=draw_card,
)

# hands is List[ResolvedHand], one per final subhand
# Convert to HandResolvedEvent for ingestion
```

**Key invariant**: All hands in a round share the same `round_id`. Attribution fields (originPlayerKey, originDecision) set only on splitIndex=0.

---

## Correctness Properties

### Action Gating
- ✅ HIT and STAND always legal
- ✅ DOUBLE legal only on 2-card hands (respects DAS)
- ✅ SPLIT legal only on pairs (respects max_split_hands)
- ✅ SURRENDER legal only on 2-card hands (respects early/late timing)

### Hand Resolution
- ✅ DOUBLE: bet doubled, exactly 1 card drawn
- ✅ SPLIT: creates 2 hands with equal bets
- ✅ SURRENDER: net = -0.5 * bet, hand ends immediately
- ✅ All hands in round share round_id
- ✅ split_index unique within round (0..N-1)
- ✅ total_split_hands consistent across all hands

### Fallback Behavior
- ✅ Preferred action used if legal
- ✅ Fallback priority: SPLIT → DOUBLE → HIT → STAND → SURRENDER
- ✅ Never returns illegal action
- ✅ Deterministic (same input → same output)

---

## Files Modified

- `backend/rules.py` - Added Action enum, allowed_actions(), fixed can_surrender()
- `backend/strategy.py` - Added FALLBACK_PRIORITY, get_action_with_gating()
- `backend/engine.py` - Added ResolvedHand, resolve_round()
- `backend/test_rules_phase2.py` - Added TestAllowedActions, TestStrategyFallback
- `backend/test_engine_phase2.py` - Created with 18 comprehensive tests

---

## Next Steps

After Tasks 2.2 & 3.1, proceed to:

1. **Task 4.1–4.4**: Simulator Extensions
   - Update simulator to use `allowed_actions()` and `resolve_round()`
   - Generate SPLIT/DOUBLE/SURRENDER hands
   - Test with various rule combinations

2. **Task 5.1–5.3**: Advice/EV Updates
   - Update advice endpoint to accept Phase 2 parameters
   - Implement EV gating (skip for split_depth > 1)
   - Return allowed_actions in response

3. **Task 6.1–6.4**: Stats Aggregation (already complete from Phase 2.0)
   - Verify SPLIT counting (once per round)
   - Verify splitSpots table building
   - Verify rounds KPI

---

## Summary

Tasks 2.2 and 3.1 establish the core Phase 2 engine logic:

- **Strategy layer** is now deterministic and never re-checks legality
- **Engine** handles splits, doubles, surrenders with correct accounting
- **Action gating** is centralized in `allowed_actions()` (single source of truth)
- **Fallback behavior** is deterministic and respects priority order
- **All tests passing** (18 engine tests + 14 strategy/allowed_actions tests)

The implementation is ready for simulator integration (Task 4.1–4.4).

