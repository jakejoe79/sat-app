# Phase 2: Production Readiness Checklist

This document captures the final production-ready gaps that must be addressed before Phase 2 implementation begins.

---

## 1. SPLIT Attribution: Deterministic, No Double-Counting

### The Problem

If SPLIT is derived from `originDecision`, you risk counting it multiple times (once per subhand in a 2-4 hand split).

### Solution: Strict Attribution Rule + Validation Invariants

**Set SPLIT metadata on exactly ONE subhand:**

```python
# When a split occurs, emit N HandResolvedEvent records:
# Hand 0 (first subhand):
HandResolvedEvent(
    roundId="uuid-123",
    handId="uuid-456",
    splitIndex=0,
    totalSplitHands=3,
    playerKey="HARD_16",  # Resolved hand key
    userAction="STAND",
    outcome="LOSS",
    netUnits=-1.0,
    originPlayerKey="PAIR_8",  # ← Set only on splitIndex=0
    originDecision="SPLIT",    # ← Set only on splitIndex=0
)

# Hand 1 (second subhand):
HandResolvedEvent(
    roundId="uuid-123",
    handId="uuid-789",
    splitIndex=1,
    totalSplitHands=3,
    playerKey="HARD_11",
    userAction="DOUBLE",
    outcome="WIN",
    netUnits=2.0,
    originPlayerKey=None,      # ← NOT set
    originDecision=None,       # ← NOT set
)

# Hand 2 (third subhand):
HandResolvedEvent(
    roundId="uuid-123",
    handId="uuid-abc",
    splitIndex=2,
    totalSplitHands=3,
    playerKey="HARD_18",
    userAction="STAND",
    outcome="PUSH",
    netUnits=0.0,
    originPlayerKey=None,      # ← NOT set
    originDecision=None,       # ← NOT set
)
```

### Validation Invariants

Add these checks during ingest to catch bad data early (especially from the new `/split_round` endpoint):

```python
def validate_split_attribution(event: dict) -> None:
    """Validate that originDecision implies splitIndex==0 and related fields."""
    origin_decision = event.get("originDecision")
    split_index = event.get("splitIndex", 0)
    origin_player_key = event.get("originPlayerKey")
    total_split_hands = event.get("totalSplitHands", 1)
    
    if origin_decision is not None:
        # If originDecision is set, these must also be true:
        assert split_index == 0, \
            f"originDecision set but splitIndex={split_index} (must be 0)"
        assert origin_player_key is not None, \
            f"originDecision set but originPlayerKey is None"
        assert total_split_hands >= 2, \
            f"originDecision set but totalSplitHands={total_split_hands} (must be >= 2)"
```

### Aggregator Rule

```python
def ingest(self, event: dict):
    # ... existing logic
    
    # Count SPLIT exactly once per round
    if event.get("originDecision") == "SPLIT" and event.get("splitIndex") == 0:
        self.actions.ingest("SPLIT")  # Count once
    
    # Build split spots table (keyed by rulesId + originPlayerKey + dealerUpcard)
    if event.get("originPlayerKey") and event.get("splitIndex") == 0:
        split_spot_key = (
            event["rulesId"],
            event["originPlayerKey"],
            event["dealerUpcard"]
        )
        self.split_spots[split_spot_key].ingest(event["netUnits"])
```

### Acceptance Criteria

- ✅ SPLIT appears exactly once in action distribution per round
- ✅ No triple-counting for 3-way splits
- ✅ splitSpots table has one entry per split round
- ✅ Validation catches bad ingest early

---

## 2. KPIs: Subhands vs Rounds (Semantic Clarity)

### The Problem

With Option A (per-subhand events), `kpis.hands` will count subhands, not rounds. This is a semantics change from Phase 1.

### Solution: Keep `hands` as Subhands, Add `rounds`

**Recommended approach (backward compatible):**

Normalize all events to have `splitIndex` and `totalSplitHands` fields (defaults: 0 and 1 for Phase 1 events). Then count rounds by counting events where `splitIndex==0`:

```python
def snapshot(self) -> dict:
    return {
        "kpis": {
            "hands": self.net.n,  # Subhands (Phase 1 semantics preserved)
            "rounds": self._count_distinct_rounds(),  # NEW: count(events where splitIndex==0)
            "netUnitsTotal": self.net.sum,
            "netUnitsPerHand": self.net.mean,
            "stdDevPerHand": self.net.stddev,
            "avgBet": self.bet.mean,
        },
        # ... rest of snapshot
    }

def _count_distinct_rounds(self) -> int:
    """
    Count distinct rounds by counting events where splitIndex==0.
    
    Every round emits exactly one "index 0" event (including non-split rounds 
    where totalSplitHands=1). This avoids O(n) set operations and memory overhead.
    """
    count = 0
    for event in self.events:
        # After normalization, all events have splitIndex (default 0)
        if event.get("splitIndex", 0) == 0:
            count += 1
    return count
```

### Normalization Invariant

For every ingested event (Phase 1 and Phase 2), ensure these fields exist:

```python
def normalize_hand_event(event):
    # ... existing normalization
    
    # Phase 2 fields (with defaults for Phase 1 backward compatibility)
    round_id = event.get("roundId", None)  # Optional, but recommended for Phase 2
    hand_id = event.get("handId", None)    # Optional, but recommended for Phase 2
    split_index = event.get("splitIndex", 0)  # Default 0 for non-split
    total_split_hands = event.get("totalSplitHands", 1)  # Default 1 for non-split
    
    return NormalizedHandEvent(
        # ... existing fields
        round_id=round_id,
        hand_id=hand_id,
        split_index=split_index,
        total_split_hands=total_split_hands,
    )
```

### Semantics

- **Phase 1**: `hands=3` means 3 hands played, `rounds=3` (each event has splitIndex=0)
- **Phase 2 (no splits)**: `hands=3` means 3 hands played, `rounds=3` (each event has splitIndex=0)
- **Phase 2 (with splits)**: `hands=5` means 5 subhands (3 from split + 2 normal), `rounds=3` (3 events with splitIndex=0)

### Acceptance Criteria

- ✅ `kpis.hands` counts subhands (backward compatible)
- ✅ `kpis.rounds` counts events where `splitIndex==0` (no set operations, O(n) single pass)
- ✅ Phase 1 sessions (no roundId) still work (splitIndex defaults to 0)
- ✅ Phase 1 UI ignores `rounds` field (additive, not breaking)

---

## 3. Snapshot Contract: Additive Evolution (No Breaking Changes)

### The Problem

Extending the snapshot schema can break Phase 1 UI if you remove/rename existing keys.

### Solution: Additive-Only Changes

**Safe snapshot evolution:**

```python
def snapshot(self) -> dict:
    return {
        # Phase 1 fields (NEVER remove/rename)
        "kpis": {
            "hands": ...,
            "netUnitsTotal": ...,
            "netUnitsPerHand": ...,
            "stdDevPerHand": ...,
            "avgBet": ...,
            # Phase 2 NEW (additive)
            "rounds": ...,
        },
        "distributions": {
            "outcomes": {...},
            "actions": {...},  # Now includes "SPLIT" counts
            "sources": {...},
            "netUnitsHistogram": [...],
        },
        "tables": {
            "topSpots": [...],
            "topMistakes": [...],
            # Phase 2 NEW (additive)
            "splitSpots": [...],
            "worstSpotsByMean": [...],
            "bestSpotsByMean": [...],
            "worstRulesetsByMean": [...],
            "bestRulesetsByMean": [...],
            "worstCasinosByMean": [...],
            "bestCasinosByMean": [...],
        },
        "series": {
            "cumulativeNet": [...],
            "seriesStats": {...},
        },
    }
```

### Rules

1. **Never remove keys** (Phase 1 UI expects them)
2. **Never rename keys** (breaks existing queries)
3. **Add new keys freely** (Phase 1 UI ignores them)
4. **New action categories OK** (distributions.actions["SPLIT"] is fine)

### Acceptance Criteria

- ✅ All Phase 1 keys present and unchanged
- ✅ New keys are additive only
- ✅ Phase 1 UI renders without errors
- ✅ Phase 2 UI can render new fields

---

## 4. RulesPreset: Edge Cases to Avoid Later

### Current Phase 2 Fields

```python
@dataclass(frozen=True, slots=True)
class RulesPreset:
    # Phase 1 fields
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
    
    # Phase 2 fields
    double_allowed_totals: tuple[int, ...] = (9, 10, 11)
    early_surrender: bool = False
    late_surrender: bool = False
    blackjack_pays_3to2_after_split: bool = False
```

### Additional "Gotchas" to Add Now

```python
    # Dealer peek affects late surrender + double/split exposure
    # (already have dealer_peeks_for_blackjack, but document its impact)
    
    # Resplit non-aces: finer control than just resplit_aces
    # (optional, but useful for casinos with "resplit any pair" rules)
    allow_resplit_non_aces: bool = True
    
    # Blackjack after split payout (already have this)
    # Ensure it's documented: most casinos pay 1:1 (not 3:2) after split
```

### Acceptance Criteria

- ✅ All Phase 2 fields present
- ✅ Edge cases documented (dealer peek, resplit non-aces, BJ payout after split)
- ✅ Immutable (frozen dataclass)
- ✅ Easy to add new presets

---

## 5. Manual Ingest UX: Server-Side Round Context

### The Problem

If client manages roundId/splitIndex, bugs can occur (mismatched totals, duplicated originDecision).

### Solution: Server-Side Round Generation

**New endpoint for split rounds:**

```python
POST /api/sessions/{id}/events/split_round
{
    "rulesId": "6D_H17_DAS_LS_3to2",
    "dealerUpcard": "6",
    "source": "manual",  # or "sim"
    "casinoLabel": "MyVegas",  # optional
    "ts": 1704067200,  # optional; backend can generate
    "originPlayerKey": "PAIR_8",
    "hands": [
        {
            "playerKey": "HARD_16",
            "action": "STAND",
            "outcome": "LOSS",
            "netUnits": -1.0,
            "betUnits": 1.0,
        },
        {
            "playerKey": "HARD_11",
            "action": "DOUBLE",
            "outcome": "WIN",
            "netUnits": 2.0,
            "betUnits": 2.0,
        },
        {
            "playerKey": "HARD_18",
            "action": "STAND",
            "outcome": "PUSH",
            "netUnits": 0.0,
            "betUnits": 1.0,
        },
    ]
}
```

**Backend logic:**

```python
@app.post("/api/sessions/{session_id}/events/split_round")
async def ingest_split_round(session_id: str, req: SplitRoundRequest):
    """
    Ingest a split round with N subhands.
    
    Backend generates:
    - roundId (UUID)
    - handId for each subhand (UUID)
    - splitIndex (0..N-1)
    - totalSplitHands (N)
    - originDecision=SPLIT (only on splitIndex=0)
    
    Stamps round-level fields (rulesId, source, casinoLabel, ts) onto every event.
    """
    session = get_session(session_id)
    round_id = str(uuid.uuid4())
    ts = req.ts or int(time.time())
    
    for split_index, hand_data in enumerate(req.hands):
        event = HandResolvedEvent(
            ts=ts,
            rulesId=req.rulesId,
            roundId=round_id,
            handId=str(uuid.uuid4()),
            splitIndex=split_index,
            totalSplitHands=len(req.hands),
            playerKey=hand_data["playerKey"],
            userAction=hand_data["action"],
            outcome=hand_data["outcome"],
            netUnits=hand_data["netUnits"],
            betUnits=hand_data["betUnits"],
            source=req.source or "manual",
            casinoLabel=req.casinoLabel,
            originPlayerKey=req.originPlayerKey if split_index == 0 else None,
            originDecision="SPLIT" if split_index == 0 else None,
        )
        await session.ingest(event)
    
    return {"success": True, "roundId": round_id, "hands_ingested": len(req.hands)}
```

### Request Schema

```python
class SplitRoundRequest(BaseModel):
    """Request to ingest a split round"""
    rulesId: str  # Required: which rules preset
    dealerUpcard: str  # Required: dealer's upcard
    source: str = "manual"  # Optional: "manual" or "sim"
    casinoLabel: Optional[str] = None  # Optional: casino/venue label
    ts: Optional[int] = None  # Optional: timestamp (backend generates if missing)
    originPlayerKey: str  # Required: original pair (e.g., "PAIR_8")
    hands: list[SplitHandData]  # Required: list of resolved subhands

class SplitHandData(BaseModel):
    """Data for one subhand in a split round"""
    playerKey: str  # e.g., "HARD_16"
    action: ActionEnum  # HIT, STAND, DOUBLE, SURRENDER
    outcome: OutcomeEnum  # WIN, LOSS, PUSH, BJ
    netUnits: float  # +1, -1, +1.5, 0
    betUnits: float  # 1.0, 2.0 (if doubled)
```

### Acceptance Criteria

- ✅ Client doesn't manage IDs
- ✅ Server generates roundId, handId, splitIndex, totalSplitHands
- ✅ originDecision set only on splitIndex=0
- ✅ Round-level fields (rulesId, source, casinoLabel, ts) stamped on all events
- ✅ No client bugs (mismatched totals, duplicated metadata)

---

## 6. EV Gating: SPLIT EV Requires Explicit Request

### The Problem

SPLIT EV is expensive (tree of multiple hands, possible resplits). Default advice should never compute it.

### Solution: Explicit SPLIT EV Gate in API

**Updated advice endpoint:**

```python
POST /api/advice
{
    "rulesId": "6D_H17_DAS_LS_3to2",
    "playerCards": ["8", "8"],
    "dealerUpcard": "6",
    "compute_ev": false,  # Default: no EV computation
    "ev_actions": null,  # Optional: list of actions to compute EV for
    "num_trials": 10000,
    "split_depth": 0
}
```

**Backend logic:**

```python
def get_advice(
    rules_id: str,
    player_cards: List[str],
    dealer_upcard: str,
    can_double: bool = True,
    can_split: bool = True,
    can_surrender: bool = True,
    compute_ev: bool = False,
    ev_actions: Optional[List[str]] = None,  # NEW: explicit action list
    num_trials: int = 10000,
    split_depth: int = 0,
) -> dict:
    """
    EV computation gates:
    1. Default advice = strategy-table recommendation (no EV)
    2. If compute_ev=True:
       - Skip EV for split_depth > 1 (too expensive)
       - SPLIT EV only if "SPLIT" in ev_actions (explicit request)
       - Compute only for actions in ev_actions (or recommended + 1-2 alternatives if None)
       - Cache by: (rulesId, player_cards, dealer_upcard, action, split_depth)
    """
    allowed_actions = {"HIT", "STAND"}
    if can_double:
        allowed_actions.add("DOUBLE")
    if can_split:
        allowed_actions.add("SPLIT")
    if can_surrender:
        allowed_actions.add("SURRENDER")
    
    recommended_action = strategy.get_action(player_key, dealer_upcard, allowed_actions)
    
    evs_by_action = None
    if compute_ev and split_depth <= 1:
        evs_by_action = {}
        
        # Determine which actions to compute EV for
        if ev_actions is not None:
            # Explicit list provided: use only these actions
            actions_to_compute = [a for a in ev_actions if a in allowed_actions]
        else:
            # Default: recommended action + 1-2 cheap alternatives (excluding SPLIT)
            actions_to_compute = [recommended_action]
            if "DOUBLE" in allowed_actions and recommended_action != "DOUBLE":
                actions_to_compute.append("DOUBLE")
            if "SURRENDER" in allowed_actions and recommended_action != "SURRENDER":
                actions_to_compute.append("SURRENDER")
        
        # Compute EV for selected actions
        for action in actions_to_compute:
            # Gate: SPLIT EV only if explicitly requested
            if action == "SPLIT" and "SPLIT" not in (ev_actions or []):
                continue
            
            # Use separate trial budgets for SPLIT vs non-split
            trials = num_trials // 2 if action == "SPLIT" else num_trials
            
            cache_key = (rules_id, tuple(player_cards), dealer_upcard, action, split_depth)
            if cache_key in self.ev_cache:
                evs_by_action[action] = self.ev_cache[cache_key]
            else:
                ev = self._compute_ev_monte_carlo(
                    player_cards, dealer_upcard, action, rules, trials
                )
                self.ev_cache[cache_key] = ev
                evs_by_action[action] = ev
    
    return {
        "recommended_action": recommended_action,
        "evs_by_action": evs_by_action,
        "explanation": f"Strategy recommendation for {player_key} vs {dealer_upcard}",
    }
```

### Request Schema

```python
class AdviceRequest(BaseModel):
    """Request model for /advice endpoint"""
    rules_id: str
    player_cards: list[str] = Field(..., min_items=1, max_items=10)
    dealer_upcard: str
    compute_ev: bool = False  # Default: no EV
    ev_actions: Optional[list[str]] = None  # NEW: explicit actions to compute EV for
    num_trials: int = Field(default=10000, ge=100, le=200000)
    split_depth: int = Field(default=0, ge=0, le=3)
```

### Behavior Rules

1. **Default (compute_ev=False)**: Return strategy recommendation only, no EV
2. **compute_ev=True, ev_actions=None**: Compute EV for recommended action + 1-2 alternatives (excluding SPLIT)
3. **compute_ev=True, ev_actions=["SPLIT"]**: Compute EV only for SPLIT (explicit request)
4. **compute_ev=True, ev_actions=["HIT", "SPLIT"]**: Compute EV for HIT and SPLIT only
5. **split_depth > 1**: Skip all EV computation (too expensive)

### Acceptance Criteria

- ✅ Default advice never computes SPLIT EV
- ✅ SPLIT EV requires explicit request (in ev_actions list)
- ✅ Separate trial budgets for split vs non-split
- ✅ Skip EV for split_depth > 1
- ✅ API is unambiguous and testable

---

## Acceptance Criteria Checklist

### Before Phase 2 Implementation Begins

- [ ] **SPLIT Attribution**
  - [ ] originDecision set only on splitIndex=0
  - [ ] Aggregator counts SPLIT exactly once per round
  - [ ] No triple-counting for 3-way splits

- [ ] **KPIs**
  - [ ] kpis.hands counts subhands (backward compatible)
  - [ ] kpis.rounds counts distinct roundId values
  - [ ] Phase 1 sessions (no roundId) still work

- [ ] **Snapshot Contract**
  - [ ] All Phase 1 keys present and unchanged
  - [ ] New keys are additive only
  - [ ] Phase 1 UI renders without errors

- [ ] **RulesPreset**
  - [ ] All Phase 2 fields present
  - [ ] Edge cases documented
  - [ ] Immutable (frozen dataclass)

- [ ] **Manual Ingest**
  - [ ] POST /api/sessions/{id}/events/split_round endpoint
  - [ ] Server generates roundId, handId, splitIndex, totalSplitHands
  - [ ] originDecision set only on splitIndex=0

- [ ] **EV Gating**
  - [ ] Default advice never computes SPLIT EV
  - [ ] SPLIT EV requires explicit request
  - [ ] Separate trial budgets for split vs non-split

### During Phase 2 Implementation

- [ ] Split round produces N events with same roundId
- [ ] Sequential splitIndex (0..N-1)
- [ ] Correct totalSplitHands
- [ ] SPLIT shows up exactly once in action distribution
- [ ] tables.splitSpots populated and stable
- [ ] Phase 1 sessions still ingest + snapshot cleanly

---

## Implementation Order

1. **Extend HandResolvedEvent** with Phase 2 fields (roundId, handId, splitIndex, etc.)
2. **Update RulesPreset** with Phase 2 fields + edge cases
3. **Implement server-side round generation** (POST /api/sessions/{id}/events/split_round)
4. **Update aggregator** with SPLIT counting logic (splitIndex=0 only)
5. **Add kpis.rounds** to snapshot
6. **Add tables.splitSpots** to snapshot
7. **Update EV gating** (skip SPLIT, separate budgets)
8. **Test Phase 1 backward compatibility** (no roundId events)
9. **E2E tests** for split rounds, SPLIT counting, KPIs

---

## Risk Mitigation

### Risk: Double-Counting SPLIT

**Mitigation**: Strict rule (originDecision only on splitIndex=0) + aggregator test

### Risk: Breaking Phase 1 UI

**Mitigation**: Additive-only snapshot changes + Phase 1 backward compatibility test

### Risk: KPI Confusion

**Mitigation**: Add kpis.rounds, document semantics (hands=subhands, rounds=distinct rounds)

### Risk: EV Explosion

**Mitigation**: Gate SPLIT EV, separate trial budgets, skip for split_depth > 1

---

## Success Criteria

Phase 2 is production-ready when:

1. ✅ Split round produces N events with same roundId, sequential splitIndex
2. ✅ SPLIT appears exactly once in action distribution per round
3. ✅ kpis.hands and kpis.rounds both correct
4. ✅ tables.splitSpots populated and stable
5. ✅ Phase 1 sessions (no roundId) still ingest + snapshot cleanly
6. ✅ Phase 1 UI renders without errors
7. ✅ All acceptance criteria met
