# Phase 1 Blackjack Engine - Code Skeleton

## Overview

This skeleton provides the minimal, working foundation for Phase 1:
- **4 rule presets** (online-casino realistic)
- **Hand resolution engine** (value calculation, dealer play, settlement)
- **Basic strategy tables** (hard/soft/pair lookup)
- **Monte Carlo EV calculator** (with caching)
- **Bulk simulator** (generate hands using strategy policy)
- **FastAPI integration** (plugs into existing session endpoints)

## File Structure

```
backend/
├── rules.py           # Rule presets (4 variants)
├── engine.py          # Hand value, dealer play, settlement
├── strategy.py        # Basic strategy tables (lookup)
├── advice.py          # Monte Carlo EV + advice engine
├── simulator.py       # Bulk hand generation
├── phase1_api.py      # FastAPI endpoints
└── models.py          # (existing) Pydantic models
```

## Rule Presets (Phase 1)

All 4 presets use **infinite-deck model** (CSM-like) for EV/advice:

| Preset ID | Decks | H17 | DAS | LS | BJ Payout | Use Case |
|-----------|-------|-----|-----|----|-----------|----|
| `8D_H17_DAS_LS_3to2` | 8 | ✓ | ✓ | ✓ | 3:2 | Very common online/live |
| `6D_H17_DAS_noLS_3to2` | 6 | ✓ | ✓ | ✗ | 3:2 | Also common; no surrender |
| `6D_S17_DAS_LS_3to2` | 6 | ✗ | ✓ | ✓ | 3:2 | Better rules baseline |
| `6D_H17_DAS_noLS_6to5` | 6 | ✓ | ✓ | ✗ | 6:5 | "Bad online table" |

**Why these 4?**
- Covers H17 vs S17 differences
- Shows impact of surrender availability
- Demonstrates 3:2 vs 6:5 payout difference
- Answers: "How much do online rules change the odds?"

## Core Components

### 1. Rules (`rules.py`)

```python
from rules import get_rules, list_rules

# Get a preset
rules = get_rules("6D_H17_DAS_LS_3to2")
print(rules.dealer_hits_soft_17)  # True
print(rules.blackjack_payout)     # 1.5

# List all
print(list_rules())  # ["8D_H17_DAS_LS_3to2", ...]
```

### 2. Engine (`engine.py`)

**Hand Value Calculation:**
```python
from engine import hand_value, player_key

cards = ["10", "5"]
value, is_soft = hand_value(cards)  # (15, False)

pkey = player_key(cards)  # "HARD_15"
```

**Settlement:**
```python
from engine import settle_hand, HandOutcome

outcome, net_units = settle_hand(
    player_cards=["10", "5", "6"],
    dealer_upcard="6",
    dealer_hole_card="K",
    player_action="STAND",
    bet_units=1.0,
    rules=rules
)
# outcome = HandOutcome.WIN
# net_units = 1.0
```

### 3. Strategy (`strategy.py`)

**Basic Strategy Lookup:**
```python
from strategy import get_strategy_table

table = get_strategy_table(rules)
action = table.get_action("HARD_12", "6")  # "STAND"
```

Supports:
- Hard hands: HARD_5 through HARD_20
- Soft hands: SOFT_13 through SOFT_20
- Pairs: PAIR_2 through PAIR_A

### 4. Advice Engine (`advice.py`)

**Get Recommendation:**
```python
from advice import get_advice

advice = get_advice(
    rules_id="6D_H17_DAS_LS_3to2",
    player_cards=["10", "5"],
    dealer_upcard="6",
    compute_ev=True,
    num_trials=10000
)

print(advice["recommended_action"])  # "STAND"
print(advice["recommended_ev"])      # 0.25
print(advice["evs_by_action"])       # {"HIT": -0.15, "STAND": 0.25}
```

**Monte Carlo EV:**
- Caches results by (rules_id, player_cards, dealer_upcard, action)
- Configurable trials (default 10,000)
- Returns expected value in units

### 5. Simulator (`simulator.py`)

**Generate Hands:**
```python
from simulator import simulate_hands

for hand_event in simulate_hands(
    rules_id="6D_H17_DAS_LS_3to2",
    num_hands=100,
    casino_label="Bellagio"
):
    print(hand_event.playerKey, hand_event.outcome)
    # Yields HandResolvedEvent objects
```

Hands follow basic strategy (no mistakes).

### 6. FastAPI Integration (`phase1_api.py`)

**Endpoints:**

```
GET    /api/phase1/rules
       → List all rule presets

GET    /api/phase1/rules/{rules_id}
       → Get details for a preset

POST   /api/phase1/advice
       ?rules_id=...&player_cards=["10","5"]&dealer_upcard=6&compute_ev=true
       → Get recommendation + optional EV

POST   /api/phase1/sessions/{session_id}/ingest
       body: HandResolvedEvent
       → Ingest hand into session stats

GET    /api/phase1/sessions/{session_id}/snapshot
       → Get current stats snapshot

POST   /api/phase1/sessions/{session_id}/simulate
       ?rules_id=...&num_hands=100
       → Simulate hands and ingest

DELETE /api/phase1/sessions/{session_id}
       → Clear session
```

## Data Flow

### Manual Play (Coach Mode)
1. Frontend: Player makes decision
2. Frontend: POST `/api/phase1/advice` → get recommended action
3. Frontend: Player acts
4. Frontend: POST `/api/phase1/sessions/{id}/ingest` with HandResolvedEvent
5. Backend: Stats aggregator updates
6. Frontend: GET `/api/phase1/sessions/{id}/snapshot` → display KPIs

### Bulk Simulation
1. Frontend: POST `/api/phase1/sessions/{id}/simulate?rules_id=...&num_hands=100`
2. Backend: Generates 100 hands using strategy policy
3. Backend: Ingests all into aggregator
4. Backend: Returns updated snapshot

## Next Steps (Phase 2+)

### Splits & Doubles
- `engine.py`: Extend `settle_hand()` to handle split hands
- `strategy.py`: Already has PAIR_* and DOUBLE actions
- `simulator.py`: Generate split/double scenarios

### Finite Shoe Model
- `rules.py`: Add `shoe_model="finite"` with penetration tracking
- `engine.py`: Replace `draw_card()` with shoe-aware drawing
- `advice.py`: Adjust EV calculations for shoe composition

### Exact EV via Recursion
- `advice.py`: Add `ExactEVCalculator` class
- Use memoization for (player_cards, dealer_upcard) → EV
- Fall back to Monte Carlo for complex states (splits, etc.)

### Surrender Logic
- `engine.py`: Add surrender settlement (return 0.5 * bet)
- `strategy.py`: Already has SURRENDER actions
- `advice.py`: Include surrender in EV comparisons

### Split Aces Handling
- Special case: split aces get only 1 card each
- `engine.py`: Add `split_aces` flag to settlement logic

## Testing Strategy

### Unit Tests
- `test_engine.py`: Hand value, dealer play, settlement
- `test_strategy.py`: Lookup correctness
- `test_advice.py`: EV caching, action selection

### Integration Tests
- `test_simulator.py`: Generate hands, verify stats
- `test_api.py`: Endpoint responses

### Property-Based Tests (PBT)
- Hand value always 0-21 or bust
- Dealer always plays to 17+
- Settlement always returns valid outcome + net_units
- EV cache always returns consistent results

## Performance Notes

### EV Caching
- Cache key: `(rules_id, player_cards, dealer_upcard, action)`
- Typical cache size: ~500-1000 entries per session
- Memory: ~1-2 MB per session

### Monte Carlo Trials
- 10,000 trials: ~100-200ms per hand (on modern CPU)
- 1,000 trials: ~10-20ms (faster, less accurate)
- Adjust based on frontend UX requirements

### Simulation Speed
- ~1000 hands/sec on modern CPU (no EV calculation)
- With EV: ~100 hands/sec (depends on trial count)

## Known Limitations (Phase 1)

1. **No splits yet** - Single hand only
2. **No doubles yet** - Can recommend but not resolve
3. **Infinite deck only** - No shoe composition tracking
4. **Basic strategy only** - No card counting, no deviations
5. **No insurance** - Not implemented
6. **No even money** - BJ vs dealer BJ always pushes
7. **Simplified strategy tables** - Use verified tables for production

## Integration Checklist

- [ ] Import `phase1_api` router into main FastAPI app
- [ ] Add `/api/phase1` prefix to routes
- [ ] Test `/api/phase1/rules` endpoint
- [ ] Test `/api/phase1/advice` endpoint
- [ ] Test `/api/phase1/sessions/{id}/ingest` endpoint
- [ ] Test `/api/phase1/sessions/{id}/simulate` endpoint
- [ ] Connect frontend to advice endpoint
- [ ] Connect frontend to ingest endpoint
- [ ] Verify stats aggregator updates correctly
- [ ] Load test with 1000+ hands

## Questions?

- **EV seems off?** Check Monte Carlo trial count and random seed
- **Strategy lookup failing?** Verify player_key format (e.g., "HARD_12")
- **Simulation too slow?** Reduce num_trials or use fewer hands
- **Cache not working?** Check cache_key generation in advice.py
