# Phase 2: Refined Architecture (Production-Ready)

## Overview

This document captures the refined Phase 2 architecture based on production experience and analytics requirements. It addresses the hidden traps in the initial Option A design and provides concrete, implementable guidance.

---

## Event Model: Option A (Refined)

### The Trap in Initial Option A

**Problem**: Encoding split context into playerKey (e.g., "PAIR_8_SPLIT_1") explodes cardinality and pollutes analytics.

**Solution**: Keep playerKey clean (spot identity only). Add separate fields for split tracking and decision attribution.

### Phase 2 Event Schema

```python
@dataclass
class HandResolvedEvent:
    # Phase 1 fields (unchanged)
    ts: int
    rulesId: str
    playerKey: str  # HARD_X / SOFT_X / PAIR_XX (clean, no split context)
    dealerUpcard: str
    userAction: ActionEnum  # HIT / STAND / DOUBLE / SURRENDER
    outcome: OutcomeEnum
    netUnits: float
    betUnits: float
    casinoLabel: Optional[str]
    source: SourceEnum
    
    # Phase 2 fields (new, optional for backward compatibility)
    roundId: str  # UUID: groups all hands from same round
    handId: str  # UUID: identifies this specific subhand
    parentHandId: Optional[str]  # For resplit lineage (optional)
    splitDepth: int  # 0 for unsplit, 1 for first split, 2 for resplit, etc.
    splitIndex: int  # 0..(totalSplitHands-1): stable ordering within round
    totalSplitHands: int  # Number of final hands in the round
    originPlayerKey: Optional[str]  # e.g., "PAIR_8" if this round started as a split
    originDecision: Optional[ActionEnum]  # Set to SPLIT when split occurred in this round
```

### Why This Works

1. **playerKey stays clean**: "HARD_16" means "hard 16", not "hard 16 from split"
2. **SPLIT decisions are analyzable**: originDecision + originPlayerKey capture the split decision
3. **No cardinality explosion**: topSpots keyed by playerKey (unchanged); splitSpots keyed by (originPlayerKey, dealerUpcard)
4. **Backward compatible**: Phase 2 fields are optional; Phase 1 events still work
5. **Resplit support ready**: splitDepth and parentHandId enable future resplit tracking

---

## Stats Aggregation: Approach A (Derive SPLIT from originDecision)

### The Challenge

Individual subhand events only have HIT/STAND/DOUBLE/SURRENDER. SPLIT decisions are not captured in the action field.

### Solution: Derive SPLIT Counts

```python
class BlackjackStatsAggregator:
    def ingest(self, event: dict):
        # Phase 1 logic (unchanged)
        self.net.ingest(event["netUnits"])
        self.actions.ingest(event["userAction"])
        self.outcomes.ingest(event["outcome"])
        # ... etc
        
        # Phase 2: Count SPLIT decisions
        if event.get("originDecision") == "SPLIT" and event.get("splitIndex") == 0:
            # Count SPLIT once per round (only on first subhand to avoid triple-counting)
            self.actions.ingest("SPLIT")
        
        # Phase 2: Build split spots table
        if event.get("originPlayerKey"):
            split_spot_key = (event["originPlayerKey"], event["dealerUpcard"])
            self.split_spots[split_spot_key].ingest(event["netUnits"])
```

### Snapshot Changes

```python
def snapshot(self) -> dict:
    return {
        "kpis": {
            "hands": self.net.n,  # Unchanged (counts all subhands)
            "netUnitsTotal": self.net.sum,  # Unchanged
            "netUnitsPerHand": self.net.mean,  # Unchanged
            "stdDevPerHand": self.net.stddev,  # Unchanged
            "avgBet": self.bet.mean,  # Unchanged
        },
        "distributions": {
            "outcomes": self.outcomes.frequencies(),  # Unchanged
            "actions": self.actions.frequencies(),  # Now includes SPLIT counts
            "sources": self.sources.frequencies(),  # Unchanged
            "netUnitsHistogram": self.histogram(),  # Unchanged
        },
        "tables": {
            "topSpots": self.top_spots(),  # Unchanged (playerKey only)
            "topMistakes": self.top_mistakes(),  # Unchanged
            "splitSpots": self.split_spots(),  # NEW: keyed by (originPlayerKey, dealerUpcard)
            "worstSpotsByMean": self.worst_spots_by_mean(),  # Unchanged
            "bestSpotsByMean": self.best_spots_by_mean(),  # Unchanged
            "worstRulesetsByMean": self.worst_rulesets_by_mean(),  # Unchanged
            "bestRulesetsByMean": self.best_rulesets_by_mean(),  # Unchanged
            "worstCasinosByMean": self.worst_casinos_by_mean(),  # Unchanged
            "bestCasinosByMean": self.best_casinos_by_mean(),  # Unchanged
        },
        "series": {
            "cumulativeNet": self.cumulative_net(),  # Unchanged
            "seriesStats": self.series_stats(),  # Unchanged
        },
    }
```

### Benefits

- **No schema expansion**: No new event types
- **Backward compatible**: Phase 1 snapshot contract unchanged
- **Analyzable SPLIT decisions**: Via originDecision + originPlayerKey
- **No cardinality explosion**: splitSpots table is separate from topSpots
- **Minimal aggregator changes**: Just add SPLIT counting logic

---

## Rules: Fold into RulesPreset

### Extended RulesPreset

```python
@dataclass(frozen=True, slots=True)
class RulesPreset:
    # Phase 1 fields (existing)
    rules_id: str
    num_decks: int
    dealer_hits_soft_17: bool
    double_after_split: bool
    blackjack_payout: float
    shoe_model: ShoeModel
    surrender_type: SurrenderType
    double_any_two: bool
    max_split_hands: int
    resplit_aces: bool
    hit_split_aces: bool
    dealer_peeks_for_blackjack: bool
    
    # Phase 2 fields (new)
    double_allowed_totals: tuple[int, ...] = (9, 10, 11)  # If not double_any_two
    early_surrender: bool = False
    late_surrender: bool = False
    blackjack_pays_3to2_after_split: bool = False  # Most casinos pay 1:1 after split
```

### Helper Functions

```python
def can_double(rules: RulesPreset, player_cards: List[str], is_split: bool) -> bool:
    if len(player_cards) != 2:
        return False
    if is_split and not rules.double_after_split:
        return False
    if rules.double_any_two:
        return True
    value, _ = hand_value(player_cards)
    return value in rules.double_allowed_totals

def can_split(rules: RulesPreset, player_cards: List[str], num_splits_so_far: int) -> bool:
    if len(player_cards) != 2 or player_cards[0] != player_cards[1]:
        return False
    if num_splits_so_far >= rules.max_split_hands - 1:
        return False
    if player_cards[0] == 'A' and not rules.resplit_aces:
        return False
    return True

def can_surrender(rules: RulesPreset, is_early: bool) -> bool:
    if is_early:
        return rules.early_surrender
    else:
        return rules.late_surrender
```

### Benefits

- **Single source of truth**: All rules in one immutable dataclass
- **No class explosion**: No separate DoubleRules, SplitRules, SurrenderRules
- **Easy to extend**: Add new presets with different Phase 2 rules
- **Frozen + slots**: Immutable, memory-efficient

---

## Strategy: Single get_action() with Rule-Aware Filtering

### Updated StrategyTable

```python
class StrategyTable:
    def get_action(
        self,
        player_key: str,
        dealer_upcard: str,
        allowed_actions: set[str],  # Comes from rules + state
    ) -> Optional[str]:
        """
        Get recommended action, respecting allowed_actions.
        
        If table says DOUBLE but can't double, fall back to next best action.
        """
        table_action = self.table.get(player_key, {}).get(dealer_upcard)
        
        if table_action not in allowed_actions:
            # Fall back to next best action
            fallback_priority = ["SPLIT", "DOUBLE", "HIT", "STAND", "SURRENDER"]
            for action in fallback_priority:
                if action in allowed_actions:
                    return action
            return None
        
        return table_action
```

### Usage

```python
# Determine allowed actions based on rules + state
allowed_actions = {"HIT", "STAND"}
if can_double(rules, player_cards, is_split=False):
    allowed_actions.add("DOUBLE")
if can_split(rules, player_cards, num_splits_so_far=0):
    allowed_actions.add("SPLIT")
if can_surrender(rules, is_early=True):
    allowed_actions.add("SURRENDER")

# Get recommended action
recommended_action = strategy.get_action(pkey, dealer_upcard, allowed_actions)
```

### Benefits

- **Single policy lookup**: Centralized logic
- **Rule-aware filtering**: No invalid actions
- **Graceful fallback**: If table says DOUBLE but can't, try next best
- **Easy to extend**: Add new actions without changing interface

---

## Hand Resolution: ResolvedHand Dataclass

### Internal Structure

```python
@dataclass(frozen=True)
class ResolvedHand:
    hand_id: str
    round_id: str
    split_depth: int  # 0 for unsplit, 1 for first split, 2 for resplit, etc.
    split_index: int  # 0..(totalSplitHands-1)
    total_split_hands: int
    player_key: str
    dealer_upcard: str
    final_action: ActionEnum  # HIT/STAND/DOUBLE/SURRENDER
    outcome: OutcomeEnum
    bet_units: float  # Per-hand bet (2x if doubled)
    net_units: float
    origin_player_key: Optional[str]
    origin_decision: Optional[ActionEnum]
```

### Bet Accounting Rules

```python
def resolve_round(
    initial_player_cards: List[str],
    dealer_upcard: str,
    dealer_hole_card: str,
    actions: List[str],  # One action per split hand
    bet_units: float,
    rules: RulesPreset,
) -> List[ResolvedHand]:
    """
    Accounting rules:
    - DOUBLE: bet_units *= 2 for that hand, draw exactly 1 card
    - SURRENDER: net_units = -0.5 * bet_units, hand ends immediately
    - BLACKJACK after split: pay 1:1 (not 3:2) unless rules.blackjack_pays_3to2_after_split
    - SPLIT: each subhand gets equal bet_units, plays independently
    """
    # ... implementation
```

### Benefits

- **Explicit bet accounting**: DOUBLE and SURRENDER handled correctly
- **Clear split tracking**: roundId, splitIndex, totalSplitHands
- **Analyzable SPLIT decisions**: originDecision, originPlayerKey
- **Resplit support ready**: splitDepth, parentHandId

---

## Advice/EV: Gated Computation

### EV Computation Gates

```python
def get_advice(
    rules_id: str,
    player_cards: List[str],
    dealer_upcard: str,
    can_double: bool = True,
    can_split: bool = True,
    can_surrender: bool = True,
    compute_ev: bool = False,
    num_trials: int = 10000,
    split_depth: int = 0,
) -> dict:
    """
    Gates:
    1. Default advice = strategy-table recommendation (no EV)
    2. If EV requested:
       - Compute only for recommended action + 1-2 alternatives (not all actions)
       - Cache by: (rulesId, player_cards, dealer_upcard, action, split_depth)
       - Skip EV for split_depth > 1 (too expensive)
    """
    # ... implementation
```

### Caching Strategy

- **Cache key**: (rulesId, player_cards, dealer_upcard, action, split_depth)
- **Gate**: Skip EV for split_depth > 1
- **Compute**: Only for recommended action + 1-2 alternatives

### Benefits

- **Tractable computation**: Gating prevents exponential explosion
- **Caching**: Prevents redundant Monte Carlo runs
- **Split depth aware**: Expensive computations skipped for deep splits

---

## UI: Hide Complexity, Let Backend Generate IDs

### Manual Ingest of Splits

**Challenge**: How do users manually ingest split hands?

**Solution**: Hide roundId/splitIndex; let backend generate them.

```tsx
{selectedAction === "SPLIT" && (
    <SplitHandLogger>
        <p>You split {originPlayerKey}. Log each hand:</p>
        <HandInput label="Hand 1" />
        <HandInput label="Hand 2" />
        <HandInput label="Hand 3" optional />
        <SubmitButton label="Log Split Round" />
    </SplitHandLogger>
)}
```

**Backend flow:**
```python
POST /api/sessions/{id}/events
{
    "originPlayerKey": "PAIR_8",
    "originDecision": "SPLIT",
    "hands": [
        {"playerKey": "HARD_16", "action": "STAND", "outcome": "LOSS", "netUnits": -1.0},
        {"playerKey": "HARD_11", "action": "DOUBLE", "outcome": "WIN", "netUnits": 2.0},
        {"playerKey": "HARD_18", "action": "STAND", "outcome": "PUSH", "netUnits": 0.0},
    ]
}
```

Backend normalizes and creates 3 HandResolvedEvent records with same roundId.

---

## Backward Compatibility

✅ **Phase 2 is fully backward compatible with Phase 1:**
- Phase 1 events (HIT/STAND only) still work
- Phase 2 fields are optional
- Stats aggregator handles both Phase 1 and Phase 2 events
- Snapshot structure unchanged (new "splitSpots" table is additive)
- Can run Phase 1 and Phase 2 simulations in same session

---

## Implementation Order

1. **Extend RulesPreset** with Phase 2 fields
2. **Add helper functions** (can_double, can_split, can_surrender)
3. **Update StrategyTable** to use get_action() with allowed_actions
4. **Implement ResolvedHand** dataclass and resolve_round()
5. **Update Simulator** to generate split/double/surrender hands
6. **Update Advice/EV** with gated computation
7. **Update Stats Aggregator** to derive SPLIT counts
8. **Update UI** (DataInput, SimulatePanel, Charts)
9. **E2E tests** (split, double, surrender scenarios)

---

## Estimated Effort

- Rules + helpers: 1-2 days
- Strategy + hand resolution: 3-4 days
- Simulator: 2-3 days
- Advice/EV: 2-3 days
- Stats aggregation: 1-2 days
- UI updates: 3-4 days
- Testing: 2-3 days

**Total: ~17-24 days** (1 developer, full-time)

---

## Key Takeaways

1. **Keep playerKey clean**: No split context encoding
2. **Use originDecision + originPlayerKey**: Capture SPLIT decisions without polluting analytics
3. **Fold rules into RulesPreset**: Single source of truth
4. **Single get_action()**: Rule-aware filtering, graceful fallback
5. **Derive SPLIT counts**: From originDecision, not from action field
6. **Gate EV computation**: Skip for deep splits, cache aggressively
7. **Hide IDs from UI**: Backend generates roundId, handId, etc.
8. **Backward compatible**: Phase 1 events still work, Phase 2 fields optional

This architecture is production-ready and scales well to Phase 3+ features.
