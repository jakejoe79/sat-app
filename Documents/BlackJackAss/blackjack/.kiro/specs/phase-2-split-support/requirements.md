# Phase 2: Split/Double/Surrender Support - Requirements

**Status**: Draft  
**Version**: 1.0.0  
**Last Updated**: March 9, 2026

---

## Overview

Phase 2 extends the Phase 1 blackjack engine to support **SPLIT**, **DOUBLE**, and **SURRENDER** actions. This enables tracking and analyzing more complex blackjack decisions and outcomes.

---

## Business Requirements

### BR1: Support Three New Actions

The system must track and analyze three new player actions:

- **SPLIT**: Player splits a pair into two independent hands
- **DOUBLE**: Player doubles their bet and receives exactly one more card
- **SURRENDER**: Player surrenders their hand and loses half their bet (early or late)

**Acceptance Criteria**:
- Backend accepts SPLIT/DOUBLE/SURRENDER in event ingestion
- Frontend UI allows manual logging of split hands
- Simulator generates split/double/surrender hands using basic strategy
- Stats aggregator counts each action separately
- Snapshot includes action distribution with SPLIT/DOUBLE/SURRENDER counts

### BR2: Track Split Rounds as Atomic Units

When a player splits, the system must track all resulting hands as part of a single "round" for analytics.

**Acceptance Criteria**:
- All hands from a split round share a `roundId`
- Each hand has a unique `handId` and `splitIndex` (0, 1, 2, ...)
- Snapshot includes a `splitSpots` table keyed by (originPlayerKey, dealerUpcard)
- SPLIT decisions are counted once per round (not once per subhand)

### BR3: Extend Rules Presets

Rules presets must support Phase 2 rule variations.

**Acceptance Criteria**:
- RulesPreset includes: `early_surrender`, `late_surrender`, `double_allowed_totals`, `blackjack_pays_3to2_after_split`
- Helper functions: `can_double()`, `can_split()`, `can_surrender()`
- Strategy table respects rule constraints (e.g., can't double if rules forbid it)

### BR4: Backward Compatibility

Phase 1 sessions and events must continue to work unchanged.

**Acceptance Criteria**:
- Phase 1 events (HIT/STAND only) ingest without modification
- Phase 2 fields are optional in event schema
- Snapshot structure unchanged (new `splitSpots` table is additive)
- Can run Phase 1 and Phase 2 simulations in same session
- Existing Phase 1 tests pass without modification

### BR5: Fast Event Ingestion

Event ingestion must remain fast even with split/double/surrender logic.

**Acceptance Criteria**:
- Single split round ingestion: < 100ms
- Batch split simulation (100 hands): < 1s
- No snapshot computation in write path (minimal response only)

---

## Functional Requirements

### FR1: Event Model (HandResolvedEvent v2)

**Phase 1 fields** (unchanged):
- `ts`: Timestamp (milliseconds)
- `rulesId`: Rule preset identifier
- `playerKey`: Player hand classification (HARD_X, SOFT_X, PAIR_XX)
- `dealerUpcard`: Dealer's visible card
- `userAction`: Action taken (HIT, STAND, DOUBLE, SURRENDER, or derived SPLIT)
- `outcome`: Hand outcome (WIN, LOSS, PUSH, BLACKJACK)
- `netUnits`: Net profit/loss for this hand
- `betUnits`: Bet amount for this hand
- `casinoLabel`: Optional casino label
- `source`: Event source (MANUAL, SIMULATE, ADVICE)

**Phase 2 fields** (new, optional):
- `roundId`: UUID grouping all hands from same round
- `handId`: UUID identifying this specific subhand
- `parentHandId`: Optional UUID for resplit lineage
- `splitDepth`: 0 for unsplit, 1 for first split, 2 for resplit, etc.
- `splitIndex`: 0..(totalSplitHands-1), stable ordering within round
- `totalSplitHands`: Number of final hands in the round
- `originPlayerKey`: Original hand classification if this round started as a split (e.g., "PAIR_8")
- `originDecision`: Original action if this round started as a split (e.g., "SPLIT")

**Invariants**:
- If `originDecision == "SPLIT"`, then `originPlayerKey` must be set
- If `splitIndex > 0`, then `roundId` must be set
- `splitIndex` must be < `totalSplitHands`
- `splitDepth` must be >= 0

### FR2: Rules Preset Extensions

**New fields in RulesPreset**:
- `double_allowed_totals`: Tuple of hand values where doubling is allowed (e.g., (9, 10, 11))
- `early_surrender`: Boolean, allow surrender before dealer checks for blackjack
- `late_surrender`: Boolean, allow surrender after dealer checks for blackjack
- `blackjack_pays_3to2_after_split`: Boolean, whether blackjack pays 3:2 after split (most casinos pay 1:1)

**Helper functions**:
- `can_double(rules, player_cards, is_split) -> bool`
- `can_split(rules, player_cards, num_splits_so_far) -> bool`
- `can_surrender(rules, is_early) -> bool`

### FR3: Snapshot Extensions

**New KPI** (additive):
- `kpis.rounds`: Count of unique roundIds (groups split hands)

**New distribution** (additive):
- `distributions.actions`: Now includes SPLIT, DOUBLE, SURRENDER counts

**New table** (additive):
- `tables.splitSpots`: Keyed by (originPlayerKey, dealerUpcard), shows performance on split decisions

**Unchanged**:
- All Phase 1 KPIs, distributions, tables remain unchanged
- `tables.topSpots` keyed by playerKey (no split context)

### FR4: API Endpoints

#### POST /api/sessions/{id}/events (Extended)

**Request body** (Phase 2 variant):
```json
{
  "originPlayerKey": "PAIR_8",
  "originDecision": "SPLIT",
  "hands": [
    {
      "playerKey": "HARD_16",
      "dealerUpcard": "6",
      "userAction": "STAND",
      "outcome": "LOSS",
      "netUnits": -1.0,
      "betUnits": 1.0
    },
    {
      "playerKey": "HARD_11",
      "dealerUpcard": "6",
      "userAction": "DOUBLE",
      "outcome": "WIN",
      "netUnits": 2.0,
      "betUnits": 2.0
    }
  ],
  "rulesId": "STANDARD",
  "casinoLabel": "optional",
  "source": "MANUAL"
}
```

**Response** (minimal, no snapshot):
```json
{
  "success": true,
  "roundId": "550e8400-e29b-41d4-a716-446655440000",
  "handsIngested": 2,
  "ts": 1710000000
}
```

**Optional query parameter**: `?includeSnapshot=true` returns full snapshot

#### POST /api/sessions/{id}/events/split_round (Alias)

Convenience endpoint, same as POST /api/sessions/{id}/events with split data.

### FR5: Simulator Extensions

**Simulator must generate**:
- Split hands (when basic strategy recommends SPLIT and rules allow)
- Double hands (when basic strategy recommends DOUBLE and rules allow)
- Surrender hands (when basic strategy recommends SURRENDER and rules allow)

**Bet accounting**:
- DOUBLE: bet_units *= 2 for that hand, draw exactly 1 card
- SPLIT: each subhand gets equal bet_units, plays independently
- SURRENDER: net_units = -0.5 * bet_units, hand ends immediately

### FR6: Advice/EV Gating

**Advice endpoint** must support:
- `can_double`, `can_split`, `can_surrender` flags (from rules)
- `compute_ev` flag (default false)
- `split_depth` parameter (default 0)

**EV computation gates**:
- Skip EV for split_depth > 1 (too expensive)
- Compute only for recommended action + 1-2 alternatives (not all actions)
- Cache by: (rulesId, player_cards, dealer_upcard, action, split_depth)

---

## Non-Functional Requirements

### NFR1: Performance

- Single split round ingestion: < 100ms
- Batch split simulation (100 hands): < 1s
- Snapshot query (10k hands): < 500ms
- No snapshot computation in write path

### NFR2: Backward Compatibility

- Phase 1 events ingest without modification
- Phase 2 fields are optional
- Snapshot structure unchanged (additive only)
- All Phase 1 tests pass

### NFR3: Data Integrity

- All hands in a split round must have same roundId
- splitIndex must be unique within a round
- originDecision must be "SPLIT" if originPlayerKey is set
- Bet accounting must be correct (DOUBLE = 2x, SURRENDER = -0.5x)

### NFR4: Scalability

- Stats aggregator must handle split/double/surrender without performance degradation
- No cardinality explosion in analytics tables
- splitSpots table keyed by (originPlayerKey, dealerUpcard) to limit size

---

## Acceptance Criteria Summary

**Phase 2 is complete when**:

1. ✅ Backend accepts SPLIT/DOUBLE/SURRENDER in event ingestion
2. ✅ Frontend UI allows manual logging of split hands
3. ✅ Simulator generates split/double/surrender hands
4. ✅ Stats aggregator counts each action separately
5. ✅ Snapshot includes splitSpots table and action distribution
6. ✅ All Phase 1 tests pass (backward compatibility)
7. ✅ E2E tests cover split/double/surrender scenarios
8. ✅ Performance targets met (< 100ms per split round, < 1s per 100 hands)
9. ✅ Documentation updated with Phase 2 features

---

## Out of Scope (Phase 3+)

- Resplit (splitDepth > 1)
- Insurance
- Even money
- Side bets
- Real-time collaboration
- User authentication
