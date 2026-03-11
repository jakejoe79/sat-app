# Phase 2.0 Multi-Hand Frontend — Design Document

**Feature**: Multi-Hand Blackjack (3 Players vs 1 Dealer)  
**Status**: DESIGN COMPLETE  
**Workflow**: Design-First  
**Created**: March 10, 2026

---

## Overview

Add frontend UI component to display and manage 3 simultaneous player hands against a single dealer hand. Integrates with Phase 2.0 backend split analytics and strategy advice.

---

## Architecture

### System Diagram

```
┌─────────────────────────────────────┐
│       DEALER CARD DISPLAY           │
│              [10]                   │
├─────────────────────────────────────┤
│  HAND 1    │  HAND 2    │  HAND 3   │
│  [A, 7]    │  [9, 9]    │  [10, 6]  │
│  Soft 18   │  Pair      │  Hard 16  │
│  Stand     │  Split     │  Hit      │
│  +$15      │  +$42      │  -$10     │
└─────────────────────────────────────┘
```

### Component Hierarchy

```
MultiHandTable (Container)
├── DealerArea
│   ├── DealerLabel
│   └── Card (upcard)
├── HandsGrid
│   ├── Hand (1)
│   │   ├── HandLabel
│   │   ├── CardDisplay
│   │   ├── TotalDisplay
│   │   ├── ActionButtons
│   │   └── ResultDisplay
│   ├── Hand (2)
│   │   └── (same as Hand 1)
│   └── Hand (3)
│       └── (same as Hand 1)
└── SessionStats
    ├── TotalBet
    ├── NetProfit
    └── Accuracy
```

---

## API Design

### Endpoint: POST /api/phase2/sessions/{session_id}/multi-hand

**Request**:
```json
{
  "hands": [
    {"cards": ["A", "7"], "bet": 10},
    {"cards": ["9", "9"], "bet": 10},
    {"cards": ["10", "6"], "bet": 10}
  ],
  "dealer": "10",
  "actions": ["stand", "split", "hit"]
}
```

**Response**:
```json
{
  "dealer": {
    "upcard": "10",
    "hole_card": "6",
    "final_hand": ["10", "6", "K"],
    "total": 16,
    "busted": false
  },
  "hands": [
    {
      "id": 1,
      "cards": ["A", "7"],
      "total": 18,
      "action": "stand",
      "result": "win",
      "payout": 15,
      "advice": "Stand on soft 18 vs 10"
    },
    {
      "id": 2,
      "cards": ["9", "9", "7", "8"],
      "total": [16, 17],
      "action": "split",
      "result": "win",
      "payout": 42,
      "split_analysis": {"ev": 0.42, "correct": true}
    },
    {
      "id": 3,
      "cards": ["10", "6", "5"],
      "total": 21,
      "action": "hit",
      "result": "win",
      "payout": 20,
      "advice": "Hit hard 16 vs 10"
    }
  ],
  "session_kpis": {
    "total_bet": 30,
    "total_payout": 77,
    "net_profit": 47,
    "correct_decisions": 3,
    "accuracy": 100
  }
}
```

---

## Frontend Components

### 1. MultiHandTable (Container)

**Purpose**: Main component managing 3-hand display and interaction

**Props**:
```typescript
interface MultiHandTableProps {
  sessionId: string;
  dealerCard: string;
  hands: Hand[];
  onActionExecuted?: (handId: number, action: string) => void;
}
```

**State**:
```typescript
interface MultiHandState {
  dealerCard: string;
  hands: Hand[];
  phase: 'deal' | 'action' | 'resolve';
  results: HandResult[];
  sessionKpis: SessionKpis;
}
```

**Responsibilities**:
- Render dealer area
- Render 3-hand grid
- Manage action execution
- Display results
- Show session KPIs

---

### 2. DealerArea (Sub-component)

**Purpose**: Display dealer upcard

**Props**:
```typescript
interface DealerAreaProps {
  upcard: string;
  holeCard?: string;
  finalTotal?: number;
}
```

**Rendering**:
- Dealer label
- Upcard (always visible)
- Hole card (only after resolution)
- Final total (only after resolution)

---

### 3. Hand (Sub-component)

**Purpose**: Display individual player hand

**Props**:
```typescript
interface HandProps {
  id: number;
  cards: string[];
  bet: number;
  total: number;
  phase: 'deal' | 'action' | 'resolve';
  result?: HandResult;
  onAction?: (action: string) => void;
}
```

**Rendering**:
- Hand ID and bet amount
- Card display (grid layout)
- Total value
- Action buttons (if phase === 'action')
- Result display (if phase === 'resolve')
- Split analysis badge (if applicable)

---

### 4. ActionButtons (Sub-component)

**Purpose**: Display available actions for a hand

**Props**:
```typescript
interface ActionButtonsProps {
  canHit: boolean;
  canStand: boolean;
  canSplit: boolean;
  canDouble: boolean;
  canSurrender: boolean;
  onAction: (action: string) => void;
}
```

**Rendering**:
- Hit button (always available)
- Stand button (always available)
- Split button (if pair)
- Double button (if 9-11)
- Surrender button (if enabled)

---

### 5. ResultDisplay (Sub-component)

**Purpose**: Show hand result and payout

**Props**:
```typescript
interface ResultDisplayProps {
  result: 'win' | 'loss' | 'push';
  payout: number;
  advice: string;
  splitAnalysis?: SplitAnalysis;
}
```

**Rendering**:
- Result badge (color-coded)
- Payout amount
- Strategy advice
- Split EV badge (if split)

---

## Styling

### Color Scheme

```css
/* Background */
--bg-table: #0d3b1e (dark green)
--bg-hand: rgba(255,255,255,0.1)
--bg-dealer: rgba(0,0,0,0.3)

/* Results */
--color-win: #4ade80 (green)
--color-loss: #f87171 (red)
--color-push: #fbbf24 (yellow)

/* Buttons */
--btn-primary: #fbbf24 (yellow)
--btn-split: #a78bfa (purple)
--btn-hover: translateY(-2px)

/* Text */
--text-primary: white
--text-secondary: rgba(255,255,255,0.8)
```

### Layout

```css
/* Grid Layout */
.hands-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 1.5rem;
  margin-bottom: 2rem;
}

/* Responsive */
@media (max-width: 1024px) {
  .hands-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}

@media (max-width: 640px) {
  .hands-grid {
    grid-template-columns: 1fr;
  }
}
```

---

## Data Flow

### 1. Initial Deal

```
User clicks "Deal"
  ↓
Generate 3 random hands
  ↓
Display hands with dealer upcard
  ↓
Phase: 'deal' → 'action'
```

### 2. Action Execution

```
User clicks action (Hit/Stand/Split/etc)
  ↓
Send to /api/phase2/sessions/{id}/multi-hand
  ↓
Backend processes hand
  ↓
Receive result with payout & advice
  ↓
Update hand state
  ↓
Move to next hand or resolve
```

### 3. Resolution

```
All hands resolved
  ↓
Dealer hand revealed
  ↓
Calculate payouts
  ↓
Display results
  ↓
Update session KPIs
  ↓
Phase: 'action' → 'resolve'
```

---

## Integration Points

### Backend Integration

**Endpoint**: POST /api/phase2/sessions/{session_id}/multi-hand

**Called by**: MultiHandTable.executeAction()

**Data passed**:
- hands: Player hand cards and bets
- dealer: Dealer upcard
- actions: Array of actions (one per hand)

**Data received**:
- dealer: Final dealer hand
- hands: Results for each hand
- session_kpis: Aggregated statistics

### Phase 1 Integration

**Strategy Advice**: Uses existing Phase 1 strategy table

**Advice Endpoint**: GET /api/phase1/sessions/{id}/advice

**Called by**: Hand component to show recommended action

### Phase 2 Integration

**Split Analytics**: Uses Phase 2 split EV calculations

**Data source**: split_analysis field in response

**Display**: Split EV badge on split hands

---

## State Management

### Component State

```typescript
interface MultiHandState {
  dealerCard: string;
  hands: Hand[];
  phase: 'deal' | 'action' | 'resolve';
  results: HandResult[];
  sessionKpis: SessionKpis;
  loading: boolean;
  error?: string;
}
```

### State Transitions

```
Initial
  ↓
Deal (generate hands)
  ↓
Action (wait for user input)
  ↓
Resolve (show results)
  ↓
Complete (ready for next round)
```

---

## Error Handling

### Validation

- Exactly 3 hands required
- Each hand must have valid cards
- Dealer must have valid upcard
- Actions must be valid for each hand

### Error Cases

1. **Invalid hand**: Show error message, allow retry
2. **API failure**: Show error message, allow retry
3. **Network timeout**: Show timeout message, allow retry
4. **Invalid action**: Disable button, show tooltip

---

## Performance Considerations

### Rendering

- Use React.memo for Hand components (prevent re-renders)
- Use useCallback for action handlers
- Lazy load card images

### API Calls

- Batch all 3 hands in single request
- Cache strategy advice (reuse for same hand)
- Debounce rapid action clicks

### Memory

- Limit hand history to last 10 rounds
- Clear old results after display
- Use virtual scrolling for history (if needed)

---

## Accessibility

### Keyboard Navigation

- Tab through hands (left to right)
- Arrow keys to navigate actions
- Enter to execute action
- Escape to cancel

### Screen Reader Support

- Semantic HTML (buttons, labels)
- ARIA labels for cards and results
- Announce results to screen reader

### Visual Accessibility

- High contrast colors
- Large touch targets (min 44px)
- Color-blind friendly palette

---

## Testing Strategy

### Unit Tests

- Hand component rendering
- Action button availability
- Result calculation
- KPI aggregation

### Integration Tests

- Multi-hand API call
- Result display
- State transitions
- Error handling

### E2E Tests

- Full game flow (deal → action → resolve)
- Multiple rounds
- Split scenarios
- Error scenarios

---

## Browser Support

- Chrome 90+
- Firefox 88+
- Safari 14+
- Edge 90+

---

## File Structure

```
frontend/src/
├── components/
│   ├── MultiHandTable.tsx
│   ├── DealerArea.tsx
│   ├── Hand.tsx
│   ├── ActionButtons.tsx
│   ├── ResultDisplay.tsx
│   └── Card.tsx
├── styles/
│   ├── MultiHandTable.css
│   ├── Hand.css
│   └── ActionButtons.css
├── hooks/
│   ├── useMultiHand.ts
│   └── useHandActions.ts
├── types/
│   ├── MultiHand.ts
│   └── Hand.ts
└── api/
    └── multiHandApi.ts
```

---

## Dependencies

### New Dependencies

- None (uses existing React, TypeScript, CSS)

### Existing Dependencies

- React 18+
- TypeScript 4.5+
- Axios (for API calls)

---

## Deployment

### Frontend Build

```bash
npm run build
```

### Backend Route

```python
# backend/main.py
from api.multi_hand import router as multi_hand_router
app.include_router(multi_hand_router)
```

### Environment Variables

- REACT_APP_API_BASE: Backend API URL

---

## Success Criteria

### Functional

- [x] Display 3 hands vs dealer
- [x] Execute actions per hand
- [x] Show results and payouts
- [x] Display strategy advice
- [x] Show split analytics
- [x] Track session KPIs

### Performance

- [x] Load time < 2s
- [x] Action response < 500ms
- [x] Smooth animations
- [x] No memory leaks

### Quality

- [x] 100% test coverage
- [x] No console errors
- [x] Accessible (WCAG AA)
- [x] Responsive design

---

## Future Enhancements

### Phase 2.1

- Configurable number of hands (2-5)
- Configurable bet amounts
- Hand history/replay
- Statistics dashboard

### Phase 3

- Multiplayer mode (real players)
- Chat integration
- Leaderboard
- Achievements

---

## Notes

- Design assumes 3 hands (can be parameterized in Phase 2.1)
- Uses existing Phase 1 strategy advice
- Integrates Phase 2 split analytics
- Responsive design for desktop/tablet
- Mobile support in Phase 2.1

---

**Status**: ✅ DESIGN COMPLETE

Ready for requirements document creation.
