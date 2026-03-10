# Phase 2: Split / Double / Surrender - Planning Guide

## Overview

Phase 2 adds three new actions to the blackjack engine: SPLIT, DOUBLE, and SURRENDER. This is the biggest change to the event model and stats aggregation since Phase 1.

**Key Decision**: How to represent multi-hand rounds in the event model.

---

## Critical Decision: Event Model for Multi-Hand Rounds

### The Problem

In Phase 1, one hand = one event. But with splits, one round can produce multiple hands:
- Player splits 8s → plays 3 hands → 3 outcomes

How do we represent this?

### Option A: One Event Per Subhand (Recommended for Phase 1→2)

**Event structure (Phase 2 fields):**
```python
HandResolvedEvent(
    # Phase 1 fields (unchanged)
    ts=...,
    rulesId=...,
    playerKey="HARD_16",  # Keep clean: spot identity only, NOT split context
    dealerUpcard=...,
    userAction=ActionEnum.STAND,
    outcome=OutcomeEnum.WIN,
    netUnits=1.0,
    source="sim",
    
    # Phase 2 fields (new, optional for backward compatibility)
    roundId: str,  # UUID: groups all hands from same round
    handId: str,  # UUID: identifies this specific subhand
    parentHandId: Optional[str],  # For resplit lineage (optional)
    splitDepth: int,  # 0 for unsplit, 1 for first split, 2 for resplit, etc.
    splitIndex: int,  # 0..(totalSplitHands-1): stable ordering within round
    totalSplitHands: int,  # Number of final hands in the round
    originPlayerKey: Optional[str],  # e.g., "PAIR_8" if this round started as a split
    originDecision: Optional[ActionEnum],  # Set to SPLIT when split occurred in this round
)
```

**Why NOT encode split context into playerKey?**
- Explodes cardinality: "PAIR_8_SPLIT_0", "PAIR_8_SPLIT_1", "PAIR_8_SPLIT_2" pollute topSpots/topMistakes
- Confuses semantics: playerKey means "spot identity" (HARD_X / SOFT_X / PAIR_XX), not split state
- Breaks Phase 1 analytics: existing queries assume playerKey is stable

**Pros:**
- Familiar event model (same as Phase 1)
- Stats aggregator mostly unchanged
- Easy to analyze individual split hands
- Backward compatible with Phase 1 analytics
- SPLIT decisions are analyzable via originDecision + originPlayerKey
- Can build "split spots" table keyed by (originPlayerKey, dealerUpcard) without polluting base keyspace

**Cons:**
- More events (3-way split = 3 events)
- Requires aggregator logic to derive SPLIT counts from originDecision

**Stats Impact:**
- KPIs: Sum netUnits across all subhands (already works)
- Distributions: Count each subhand action separately (mostly works)
- Tables: Keep topSpots keyed by playerKey (unchanged); add separate "split spots" table keyed by (originPlayerKey, dealerUpcard)
- Series: Cumulative net includes all subhands (works)
- **SPLIT counting**: Derive from originDecision (see below)

### Option B: One Event Per Round with Embedded Arrays (Compact)

**Event structure:**
```python
RoundResolvedEvent(
    ts=...,
    rulesId=...,
    playerKey="PAIR_8",  # Initial hand
    dealerUpcard=...,
    hands=[
        {
            "playerCards": ["8", "8"],
            "action": "STAND",
            "outcome": "WIN",
            "netUnits": 1.0,
        },
        {
            "playerCards": ["8", "3"],
            "action": "HIT",
            "outcome": "LOSS",
            "netUnits": -1.0,
        },
        # ... more hands
    ],
    totalNetUnits=-1.0,  # Sum of all hands
    source="sim",
)
```

**Pros:**
- Compact (1 event per round, not per subhand)
- Preserves round context
- Easier to correlate decisions

**Cons:**
- New event schema (breaking change)
- Stats aggregator must be redesigned for nested data
- Harder to analyze individual split hands
- Not backward compatible with Phase 1

**Stats Impact:**
- KPIs: Use totalNetUnits (works)
- Distributions: Must iterate hands[] array (redesign needed)
- Tables: Must flatten hands[] for analysis (complex)
- Series: Use totalNetUnits (works)

### Recommendation

**Use Option A (per-subhand events)** for Phase 2:
- Minimal changes to existing stats aggregator
- Backward compatible with Phase 1 analytics
- Easier to implement incrementally
- Can always migrate to Option B later if needed

---

## Phase 2A: Engine Implementation

### 1. Rules Implementation

**Recommendation**: Fold Phase 2 rules into existing `RulesPreset` (don't create 3 new rule classes).

**Extend RulesPreset with Phase 2 fields:**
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

**Helper functions (module-level or RulesPreset methods):**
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

**Benefits:**
- Single source of truth for all rules
- Immutable presets (frozen dataclass)
- Easy to add new presets with different Phase 2 rules
- No class explosion

### 2. Strategy Extension

**Recommendation**: Keep single `get_action()` with rule-aware filtering. Don't split into 4 getters.

**Updated StrategyTable:**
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
        
        Args:
            player_key: e.g., "HARD_12", "SOFT_18", "PAIR_8"
            dealer_upcard: "2"-"A"
            allowed_actions: set of actions that are legal (HIT, STAND, DOUBLE, SPLIT, SURRENDER)
        
        Returns:
            Recommended action from allowed_actions, or None if no valid action
        """
        # Look up table recommendation
        table_action = self.table.get(player_key, {}).get(dealer_upcard)
        
        if table_action not in allowed_actions:
            # Fall back to next best action
            # Priority: SPLIT > DOUBLE > HIT > STAND > SURRENDER
            fallback_priority = ["SPLIT", "DOUBLE", "HIT", "STAND", "SURRENDER"]
            for action in fallback_priority:
                if action in allowed_actions:
                    return action
            return None
        
        return table_action
```

**Usage in simulator:**
```python
def generate_hand(self, ts: int, casino_label: str = None) -> HandResolvedEvent:
    player_cards = [draw_card(), draw_card()]
    dealer_upcard = draw_card()
    pkey = player_key(player_cards)
    
    # Determine allowed actions based on rules + state
    allowed_actions = {"HIT", "STAND"}
    if can_double(self.rules, player_cards, is_split=False):
        allowed_actions.add("DOUBLE")
    if can_split(self.rules, player_cards, num_splits_so_far=0):
        allowed_actions.add("SPLIT")
    if can_surrender(self.rules, is_early=True):
        allowed_actions.add("SURRENDER")
    
    # Get recommended action
    recommended_action = self.strategy.get_action(pkey, dealer_upcard, allowed_actions)
    
    # ... rest of hand resolution
```

**Benefits:**
- Single policy lookup (centralized logic)
- Rule-aware filtering (no invalid actions)
- Graceful fallback (if table says DOUBLE but can't, try next best)
- Easy to extend with new actions

### 3. Hand Resolution (Multi-Hand Support)

**Internal data structure:**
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
    final_action: ActionEnum  # HIT/STAND/DOUBLE/SURRENDER (SPLIT handled via origin fields)
    outcome: OutcomeEnum
    bet_units: float  # Per-hand bet (2x if doubled)
    net_units: float
    origin_player_key: Optional[str]  # e.g., "PAIR_8" if this round started as a split
    origin_decision: Optional[ActionEnum]  # Set to SPLIT when split occurred
```

**Key accounting rules:**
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
    Resolve a round with potential splits.
    
    Accounting rules:
    - DOUBLE: bet_units *= 2 for that hand, draw exactly 1 card
    - SURRENDER: net_units = -0.5 * bet_units, hand ends immediately
    - BLACKJACK after split: pay 1:1 (not 3:2) unless rules.blackjack_pays_3to2_after_split
    - SPLIT: each subhand gets equal bet_units, plays independently
    
    Returns:
        List of ResolvedHand (one per final subhand)
    """
    round_id = str(uuid.uuid4())
    resolved_hands = []
    
    # Check if initial hand is a split
    origin_player_key = None
    origin_decision = None
    if len(initial_player_cards) == 2 and initial_player_cards[0] == initial_player_cards[1]:
        origin_player_key = player_key(initial_player_cards)
        origin_decision = ActionEnum.SPLIT
    
    # Resolve each split hand
    for split_index, action in enumerate(actions):
        # ... resolve this hand
        # Apply bet sizing: if action == DOUBLE, bet_units *= 2
        # Apply surrender: if action == SURRENDER, net_units = -0.5 * bet_units
        
        resolved_hands.append(ResolvedHand(
            hand_id=str(uuid.uuid4()),
            round_id=round_id,
            split_depth=0,  # TODO: track resplit depth
            split_index=split_index,
            total_split_hands=len(actions),
            player_key=player_key(player_cards),
            dealer_upcard=dealer_upcard,
            final_action=action,
            outcome=outcome,
            bet_units=bet_units,  # Adjusted for DOUBLE
            net_units=net_units,  # Adjusted for SURRENDER
            origin_player_key=origin_player_key,
            origin_decision=origin_decision,
        ))
    
    return resolved_hands
```

**Benefits:**
- Explicit bet accounting (DOUBLE, SURRENDER)
- Clear split tracking (roundId, splitIndex, totalSplitHands)
- Analyzable SPLIT decisions (originDecision, originPlayerKey)
- Resplit support ready (splitDepth, parentHandId)

### 4. Simulator Update

Update `HandSimulator` to generate split/double/surrender hands:

```python
class HandSimulator:
    def generate_hand(self, ts: int, casino_label: str = None) -> HandResolvedEvent:
        # Generate initial hand
        player_cards = [draw_card(), draw_card()]
        dealer_upcard = draw_card()
        
        # Check for split opportunity
        if self.strategy.should_split(player_key, dealer_upcard):
            # Handle split
            outcomes = self.resolve_split(...)
            # Yield multiple events (Option A) or one event (Option B)
        
        # Check for double opportunity
        elif self.strategy.should_double(player_key, dealer_upcard):
            # Handle double
            player_cards.append(draw_card())
            outcome, net_units = settle_hand(...)
        
        # Check for surrender opportunity
        elif self.strategy.should_surrender(player_key, dealer_upcard):
            # Handle surrender
            outcome, net_units = (HandOutcome.LOSS, -0.5 * bet_units)
        
        # Otherwise, normal play
        else:
            outcome, net_units = settle_hand(...)
        
        return HandResolvedEvent(...)
```

### 5. Advice/EV for Phase 2

**Warning**: Monte Carlo for SPLIT is more complex than Phase 1 (tree of multiple hands, possible resplits, DAS, etc.).

**Practical gates to keep Phase 2 manageable:**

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
    split_depth: int = 0,  # Phase 2: track split depth
) -> dict:
    """
    Get strategy recommendation for Phase 2 actions.
    
    EV computation gates:
    1. Default advice = strategy-table recommendation (no EV)
    2. If EV requested:
       - Compute only for recommended action vs 1-2 alternatives (not all actions)
       - Cache by normalized key: (rulesId, player_cards, dealer_upcard, can_split, can_double, can_surrender, split_depth)
       - Skip EV for split scenarios if split_depth > 0 (too expensive)
    
    Returns:
        {
            "recommended_action": "HIT" | "STAND" | "DOUBLE" | "SPLIT" | "SURRENDER",
            "evs_by_action": {
                "HIT": 0.15,
                "STAND": 0.10,
                "DOUBLE": 0.20,
                "SPLIT": 0.18,
                "SURRENDER": -0.50,
            } if compute_ev else None,
            "explanation": "..."
        }
    """
    # Get strategy recommendation
    allowed_actions = {"HIT", "STAND"}
    if can_double:
        allowed_actions.add("DOUBLE")
    if can_split:
        allowed_actions.add("SPLIT")
    if can_surrender:
        allowed_actions.add("SURRENDER")
    
    recommended_action = strategy.get_action(player_key, dealer_upcard, allowed_actions)
    
    # Compute EV only if requested and not too deep in split tree
    evs_by_action = None
    if compute_ev and split_depth <= 1:  # Gate: skip EV for deep splits
        # Compute EV for recommended action + 1-2 alternatives
        alternatives = [recommended_action]
        if "DOUBLE" in allowed_actions and recommended_action != "DOUBLE":
            alternatives.append("DOUBLE")
        if "SPLIT" in allowed_actions and recommended_action != "SPLIT":
            alternatives.append("SPLIT")
        
        evs_by_action = {}
        for action in alternatives:
            cache_key = (rules_id, tuple(player_cards), dealer_upcard, action, split_depth)
            if cache_key in self.ev_cache:
                evs_by_action[action] = self.ev_cache[cache_key]
            else:
                ev = self._compute_ev_monte_carlo(
                    player_cards, dealer_upcard, action, rules, num_trials
                )
                self.ev_cache[cache_key] = ev
                evs_by_action[action] = ev
    
    return {
        "recommended_action": recommended_action,
        "evs_by_action": evs_by_action,
        "explanation": f"Strategy recommendation for {player_key} vs {dealer_upcard}",
    }
```

**Caching strategy:**
- Cache key includes: rulesId, player_cards, dealer_upcard, action, split_depth
- Gate EV computation: skip for split_depth > 1 (too expensive)
- Compute only for recommended action + 1-2 alternatives (not all actions)

**Benefits:**
- Keeps EV computation tractable
- Caching prevents redundant Monte Carlo runs
- Split depth gating prevents exponential explosion

---

## Phase 2B: Stats + UI

### Stats Aggregation (Option A: Per-Subhand Events)

**Key insight**: SPLIT decisions are not captured in individual subhand events (they only have HIT/STAND/DOUBLE/SURRENDER). You must derive SPLIT counts from originDecision.

#### Approach A (Recommended): Derive SPLIT from originDecision

**Aggregator changes:**
```python
class BlackjackStatsAggregator:
    def ingest(self, event: dict):
        # Phase 1 logic (unchanged)
        self.net.ingest(event["netUnits"])
        self.actions.ingest(event["userAction"])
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

**Snapshot changes:**
```python
def snapshot(self) -> dict:
    return {
        "kpis": {...},  # Unchanged
        "distributions": {
            "outcomes": {...},  # Unchanged
            "actions": {...},  # Now includes SPLIT counts
            "sources": {...},  # Unchanged
        },
        "tables": {
            "topSpots": [...],  # Unchanged (playerKey only)
            "topMistakes": [...],  # Unchanged
            "splitSpots": [...],  # NEW: keyed by (originPlayerKey, dealerUpcard)
            "worstSpotsByMean": [...],  # Unchanged
            "bestSpotsByMean": [...],  # Unchanged
            # ... etc
        },
        "series": {...},  # Unchanged
    }
```

**Benefits:**
- Keeps "one resolved hand per event" contract intact
- No schema expansion (no new event types)
- SPLIT decisions are analyzable without polluting playerKey
- Can build "split spots" table without cardinality explosion
- Backward compatible with Phase 1 (originDecision is optional)

#### Why NOT Approach B (separate RoundDecisionEvent)?

Approach B would add a new event type:
```python
RoundDecisionEvent(
    roundId=...,
    originPlayerKey="PAIR_8",
    dealerUpcard="6",
    decision=ActionEnum.SPLIT,
    netUnits=0,  # Decision events don't contribute to net
)
```

**Cons:**
- Schema expansion (stats layer now handles 2 event types)
- Must carefully exclude decision events from KPIs (hands count, histograms, etc.)
- More complex aggregator logic
- Breaks Phase 1 snapshot contract (new event type)

**Verdict**: Approach A is safer for Phase 1→2 migration.

### UI Updates

#### DataInput Component (Manual Ingest)

**Challenge**: How do users manually ingest split hands?

**Recommended approach**: Hide roundId/splitIndex complexity; let backend generate them.

```tsx
<DataInput>
  <RulesDropdown />
  <PlayerKeyInput />
  <DealerUpcardInput />
  
  {/* Phase 2: Action selection */}
  <ActionButtons>
    <Button action="HIT" />
    <Button action="STAND" />
    <Button action="DOUBLE" enabled={canDouble} />
    <Button action="SPLIT" enabled={canSplit} />
    <Button action="SURRENDER" enabled={canSurrender} />
  </ActionButtons>
  
  {/* For splits: UI to log multiple hands */}
  {selectedAction === "SPLIT" && (
    <SplitHandLogger>
      <p>You split {originPlayerKey}. Log each hand:</p>
      <HandInput label="Hand 1" />
      <HandInput label="Hand 2" />
      <HandInput label="Hand 3" optional />
      <SubmitButton label="Log Split Round" />
    </SplitHandLogger>
  )}
  
  <BetUnitsInput />
  <NetUnitsInput />
  <SubmitButton />
</DataInput>
```

**Backend flow:**
```python
POST /api/sessions/{id}/events
{
    "roundId": null,  # Backend generates
    "originPlayerKey": "PAIR_8",
    "originDecision": "SPLIT",
    "hands": [
        {
            "playerKey": "HARD_16",
            "action": "STAND",
            "outcome": "LOSS",
            "netUnits": -1.0,
        },
        {
            "playerKey": "HARD_11",
            "action": "DOUBLE",
            "outcome": "WIN",
            "netUnits": 2.0,
        },
        {
            "playerKey": "HARD_18",
            "action": "STAND",
            "outcome": "PUSH",
            "netUnits": 0.0,
        },
    ]
}
```

Backend normalizes and creates 3 HandResolvedEvent records with same roundId.

#### Simulator UI
```tsx
<SimulatePanel>
  <RulesDropdown />
  <NumHandsInput />
  
  {/* Phase 2: Rules toggles */}
  <RulesToggle>
    <Checkbox label="Resplit Aces" />
    <Checkbox label="Hit Split Aces" />
    <Checkbox label="Double After Split" />
    <Checkbox label="Early Surrender" />
    <Checkbox label="Late Surrender" />
  </RulesToggle>
  
  <SimulateButton />
</SimulatePanel>
```

#### Charts/Tables
- Top Spots: Keep keyed by playerKey (unchanged)
- Split Spots: NEW table keyed by (originPlayerKey, dealerUpcard)
- Action Distributions: Include SPLIT counts (derived from originDecision)
- Best/Worst Spots: Filter by split state if needed

---

## Phase 2C: Testing

### E2E Tests
- [ ] Split 8s, play all 3 hands
- [ ] Double on 11 vs 6
- [ ] Surrender on 16 vs 10
- [ ] Resplit aces (if allowed)
- [ ] Hit split aces (if allowed)
- [ ] Double after split (if allowed)
- [ ] Verify EV calculations for split hands
- [ ] Load test with 10k+ hands including splits

### Unit Tests
- [ ] StrategyTable.get_split_action()
- [ ] StrategyTable.get_double_action()
- [ ] StrategyTable.get_surrender_action()
- [ ] resolve_round() with splits
- [ ] resolve_round() with doubles
- [ ] resolve_round() with surrenders
- [ ] Bet sizing for splits/doubles

---

## Implementation Order

1. **Rules classes** (DOUBLE, SPLIT, SURRENDER)
2. **Strategy extension** (get_split_action, get_double_action, etc.)
3. **Hand resolution** (resolve_round with splits)
4. **Simulator** (generate split/double/surrender hands)
5. **Advice/EV** (compute EV for Phase 2 actions)
6. **Stats aggregation** (ensure it handles split events)
7. **UI updates** (DataInput, SimulatePanel, Charts)
8. **E2E tests** (verify all flows)

---

## Backward Compatibility

Phase 2 is **mostly backward compatible** with Phase 1:
- Phase 1 events (HIT/STAND only) still work
- Stats aggregator handles both Phase 1 and Phase 2 events
- UI gracefully handles missing DOUBLE/SPLIT/SURRENDER actions
- Can run Phase 1 and Phase 2 simulations in same session

**Breaking changes:**
- None (if using Option A: per-subhand events)

---

## Estimated Effort

- Rules implementation: 2-3 days
- Strategy extension: 2-3 days
- Hand resolution: 3-4 days
- Simulator: 2-3 days
- Advice/EV: 2-3 days
- Stats aggregation: 1-2 days
- UI updates: 3-4 days
- Testing: 2-3 days

**Total: ~20-25 days** (assuming 1 developer, full-time)

---

## Questions for Design Review

1. **Event model**: Option A (per-subhand) or Option B (round with arrays)?
2. **Strategy tables**: Should we use existing basic strategy tables, or compute optimal play?
3. **EV caching**: How aggressive should we cache EV for split scenarios?
4. **UI complexity**: Should we expose all rules toggles, or just the most common ones?
5. **Backward compatibility**: Do we need to support Phase 1 events indefinitely?
