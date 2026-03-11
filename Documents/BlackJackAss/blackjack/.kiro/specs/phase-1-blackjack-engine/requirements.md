# Phase 1: Blackjack Engine - Requirements

## Overview
Build a production-ready blackjack game engine with strategy advice and EV computation. The engine resolves hands according to configurable rule presets, provides optimal action recommendations via basic strategy lookup, and computes expected value (EV) for each legal action using Monte Carlo simulation.

---

## Core Requirements

### R1: Hand Resolution Engine
**User Story:** As a simulator/coach, I need to resolve a single blackjack hand from initial deal through settlement, so I can track outcomes and compute statistics.

**Acceptance Criteria:**
- Engine accepts: player cards, dealer upcard, player action (HIT/STAND/DOUBLE/SPLIT/SURRENDER), rules preset
- Engine returns: final player total, final dealer total, outcome (WIN/LOSS/PUSH/BLACKJACK), net units won/lost
- Dealer plays automatically according to rules (H17 vs S17)
- Handles all hand types: hard totals, soft totals, pairs
- Splits are NOT required in Phase 1 (single-action hands only)
- Doubles and surrenders are supported
- Settlement correctly computes net units based on bet and outcome

### R2: Rule Presets (4 Variants)
**User Story:** As a player, I need to compare strategy and EV across different casino rule sets, so I understand how rules affect my edge.

**Acceptance Criteria:**
- Support exactly 4 presets:
  - `8D_H17_DAS_LS_3to2`: 8 decks, dealer hits soft 17, double after split, late surrender, 3:2 BJ
  - `6D_H17_DAS_noLS_3to2`: 6 decks, H17, DAS, no surrender, 3:2 BJ
  - `6D_S17_DAS_LS_3to2`: 6 decks, dealer stands soft 17, DAS, late surrender, 3:2 BJ
  - `6D_H17_DAS_noLS_6to5`: 6 decks, H17, DAS, no surrender, 6:5 BJ (bad rules)
- Each preset is immutable and versioned
- Rules are applied consistently during hand resolution and strategy lookup

### R3: Basic Strategy Lookup
**User Story:** As a coach, I need to recommend the optimal action for any player hand vs dealer upcard, so users learn correct strategy.

**Acceptance Criteria:**
- Strategy lookup returns recommended action (HIT/STAND/DOUBLE/SURRENDER) for any legal spot
- Lookup is deterministic and instant (O(1) or O(log n))
- Lookup respects rule constraints (e.g., no DOUBLE if rules forbid it, no SURRENDER if not allowed)
- Covers all hard totals (5–20), soft totals (A2–A9), and pairs (AA–99)
- Strategy tables are per-preset (different tables for H17 vs S17, DAS vs noDAS, etc.)
- Lookup returns None/error if spot is invalid or already busted

### R4: EV Computation via Monte Carlo
**User Story:** As a player, I need to see the expected value of each legal action, so I understand the long-term impact of my decisions.

**Acceptance Criteria:**
- `/advice` endpoint computes EV for all legal actions at a given spot
- EV is computed using Monte Carlo simulation (20,000 trials default, configurable)
- Infinite-deck model (probabilities don't change as cards are dealt)
- Returns: recommended_action, recommended_ev, optional evs_by_action map
- Results are cached by (rules_id, player_cards, dealer_upcard, action_constraints)
- Cache is per-session or global (configurable)
- EV computation is fast enough for real-time advice (<500ms per spot)

### R5: Advice Endpoint
**User Story:** As a frontend, I need a single endpoint that returns strategy advice and EV for a given spot, so I can display it to the user.

**Acceptance Criteria:**
- Endpoint: `POST /advice`
- Input: `{ rules_id, player_cards, dealer_upcard, can_double, can_split, can_surrender }`
- Output: `{ player_key, recommended_action, recommended_ev, evs (optional), explanation }`
- Explanation is human-readable (e.g., "Stand vs 6 because dealer bust frequency is high")
- Endpoint is stateless (no session required)
- Response time <500ms for cached spots, <2s for uncached

### R6: Hand Event Logging
**User Story:** As analytics, I need to log each decision point in a hand, so I can analyze strategy adherence and outcomes.

**Acceptance Criteria:**
- Each hand generates one `HandResolvedEvent` with:
  - Timestamp, rules_id, player_key, dealer_upcard
  - User action, recommended action, outcome, net units
  - Recommended EV at initial decision point
  - Optional: casino label, source (manual/sim)
- Event is logged to session store (memory or tempdb)
- Event is ingested into stats aggregator
- Event schema is stable and versioned

### R7: Simulator Integration
**User Story:** As a simulator, I need to bulk-generate hands using basic strategy, so I can run 10k+ hand simulations quickly.

**Acceptance Criteria:**
- Simulator accepts: rules_id, num_hands, seed (optional)
- Simulator generates hands using basic strategy policy (no EV computation per hand)
- Each hand is resolved and logged
- Simulator returns: list of HandResolvedEvent objects
- Simulator runs at >1000 hands/sec (no MC EV per hand)
- Simulator is deterministic (same seed = same sequence)

### R8: Error Handling
**User Story:** As a developer, I need clear error messages when invalid inputs are provided, so I can debug issues quickly.

**Acceptance Criteria:**
- Invalid rules_id returns 400 with message
- Invalid player_cards (e.g., 3 cards, invalid rank) returns 400
- Invalid dealer_upcard returns 400
- Impossible spots (e.g., player already busted) return 400
- All errors include a descriptive message and error code

---

## Data Models

### RulesPreset
```
{
  rules_id: string (e.g., "8D_H17_DAS_LS_3to2")
  num_decks: int (6 or 8)
  dealer_hits_soft_17: bool (H17 vs S17)
  double_after_split: bool (DAS)
  late_surrender: bool
  blackjack_payout: float (1.5 for 3:2, 1.2 for 6:5)
}
```

### HandResolvedEvent
```
{
  ts: int (unix timestamp)
  rules_id: string
  player_key: string (e.g., "HARD_12", "SOFT_18", "PAIR_AA")
  dealer_upcard: string (e.g., "6", "A")
  user_action: string (HIT/STAND/DOUBLE/SURRENDER)
  recommended_action: string
  outcome: string (WIN/LOSS/PUSH/BLACKJACK)
  net_units: float
  bet_units: float
  recommended_ev: float (EV of recommended action at initial spot)
  casino_label: string (optional)
  source: string (optional, "manual" or "sim")
}
```

### AdviceResponse
```
{
  player_key: string
  recommended_action: string
  recommended_ev: float
  evs: { HIT: float, STAND: float, DOUBLE: float, SURRENDER: float } (optional)
  explanation: string
}
```

---

## Non-Functional Requirements

### Performance
- Strategy lookup: <1ms
- EV computation (cached): <10ms
- EV computation (uncached, 20k trials): <500ms
- Simulator: >1000 hands/sec
- Memory: <100MB for 10k cached EV results

### Reliability
- Hand resolution is deterministic (same input = same output)
- EV computation is reproducible (same seed = same result)
- No data loss during session (events persisted to store)

### Maintainability
- EV interface is abstracted (Monte Carlo now, exact recursion later)
- Strategy tables are data-driven (not hardcoded logic)
- Rules are configurable (new presets can be added without code changes)

---

## Out of Scope (Phase 2+)

- Splits (resplit aces, hit split aces)
- Finite-shoe composition tracking
- Exact recursive EV computation
- Insurance, even money, side bets
- Multi-hand play
- Betting strategy (Kelly, flat bet, etc.)
- Persistent database (only in-memory/tempdb for now)

---

## Success Criteria

1. Engine resolves 10,000 hands in <10 seconds
2. Strategy advice is correct for all 4 presets (validated against reference tables)
3. EV computation matches Monte Carlo reference implementation (within 0.01 EV)
4. All 4 rule presets are supported and tested
5. Advice endpoint responds in <500ms for cached spots
6. Hand events are logged and ingested into stats aggregator
7. Simulator generates deterministic sequences
8. All error cases return appropriate 400/500 responses
