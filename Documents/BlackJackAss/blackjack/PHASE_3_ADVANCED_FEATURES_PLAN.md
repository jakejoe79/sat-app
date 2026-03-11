# Phase 3: Advanced Features — Planning & Execution

**Status**: READY TO START  
**Date**: March 11, 2026  
**Estimated Duration**: 2-3 hours  
**Priority**: High-value features for production

---

## Phase 3 Overview

Phase 3 adds sophisticated gameplay features that significantly enhance user experience and engagement:

| Feature | Complexity | Time | Value |
|---------|-----------|------|-------|
| Split Hands | High | 45 min | Critical |
| Insurance & Surrender | Medium | 30 min | Important |
| Session Persistence | Medium | 30 min | Important |
| Multiplayer Foundation | High | 60 min | Future-ready |
| Testing Suite | Medium | 45 min | Quality |
| Animation Polish | Low | 30 min | UX |
| Production Deployment | Medium | 30 min | Go-live |

**Total**: ~270 minutes (4.5 hours)

---

## Feature 1: Split Hands (45 min)

### What It Does
Allows players to split pairs into two separate hands, each with its own bet and play sequence.

### Implementation Plan

**Backend Changes** (20 min)
```python
# multi_hand_api.py - Add split logic
def handle_split(hand: Hand, new_card: str) -> SplitHands:
    """Split a pair into two hands"""
    if not is_pair(hand.cards):
        raise ValueError("Cannot split non-pair")
    
    # Create two new hands
    hand_a = Hand(
        id=f"{hand.id}a",
        cards=[hand.cards[0], new_card],
        bet=hand.bet,
        is_split=True
    )
    hand_b = Hand(
        id=f"{hand.id}b",
        cards=[hand.cards[1], new_card],
        bet=hand.bet,
        is_split=True
    )
    
    return SplitHands(hand_a=hand_a, hand_b=hand_b)

# Handle Aces (special case)
def handle_ace_split(hand: Hand) -> SplitHands:
    """Aces get only one card each, no resplit"""
    # Each ace gets one card, then hand is complete
    pass
```

**Frontend Changes** (25 min)
```typescript
// MultiHandTable.tsx - Add split state
interface SplitState {
  parentHandId: string;
  handA: Hand;
  handB: Hand;
  currentlyPlaying: 'a' | 'b';
}

// Add split button logic
const handleSplit = async (handId: string) => {
  const response = await fetch(`/api/phase2/sessions/${sessionId}/split`, {
    method: 'POST',
    body: JSON.stringify({ hand_id: handId })
  });
  
  const { hand_a, hand_b } = await response.json();
  setSplitState({ parentHandId: handId, handA: hand_a, handB: hand_b });
};

// Play both hands sequentially
const playNextSplitHand = () => {
  if (splitState.currentlyPlaying === 'a') {
    setSplitState(prev => ({ ...prev, currentlyPlaying: 'b' }));
  } else {
    // Both hands played, resolve
    resolveSplitHands();
  }
};
```

### Edge Cases
- ✅ Aces: Only 1 card each, no resplit
- ✅ 10-value cards: Can split (10, J, Q, K all count as 10)
- ✅ Resplit limit: Usually allow 1 resplit (4 hands max)
- ✅ Bet doubling: Each split hand gets same bet as original

### Testing
```typescript
test('splits pair into two hands with same bet');
test('aces get only one card each');
test('10-value cards can be split');
test('cannot resplit more than once');
test('split hands play sequentially');
```

---

## Feature 2: Insurance & Surrender (30 min)

### Insurance (15 min)
Side bet when dealer shows Ace. Pays 2:1 if dealer has blackjack.

```typescript
interface InsuranceOffer {
  dealerUpcard: 'A';
  maxInsurance: number; // 0.5 * original bet
  playerBet: number;
}

const handleInsurance = async (amount: number) => {
  const response = await fetch(`/api/phase2/sessions/${sessionId}/insurance`, {
    method: 'POST',
    body: JSON.stringify({ amount })
  });
  
  const { dealer_has_blackjack, payout } = await response.json();
  // If dealer has blackjack: payout = amount * 2
  // If not: lose insurance bet
};
```

### Surrender (15 min)
Forfeit half the bet, end hand immediately. Only on first two cards.

```typescript
const handleSurrender = async (handId: string) => {
  const response = await fetch(`/api/phase2/sessions/${sessionId}/surrender`, {
    method: 'POST',
    body: JSON.stringify({ hand_id: handId })
  });
  
  const { payout } = await response.json();
  // Payout = original_bet * 0.5
};
```

### Rules
- Insurance: Only when dealer shows Ace
- Surrender: Only on first action (2 cards)
- Both: Optional, player decides

---

## Feature 3: Session Persistence (30 min)

### LocalStorage Strategy
```typescript
interface SessionState {
  playerBalance: number;
  currentHands: Hand[];
  dealerCards: Card[];
  gamePhase: 'betting' | 'playerTurn' | 'dealerTurn' | 'complete';
  timestamp: number;
  sessionId: string;
}

// Auto-save after every action
const saveSessionState = (state: SessionState) => {
  localStorage.setItem('blackjack_session', JSON.stringify(state));
};

// Restore on page reload
useEffect(() => {
  const saved = localStorage.getItem('blackjack_session');
  if (saved) {
    const state = JSON.parse(saved);
    // Restore game state
    setPlayerBalance(state.playerBalance);
    setCurrentHands(state.currentHands);
    // etc.
  }
}, []);

// Clear after game complete
const clearSessionState = () => {
  localStorage.removeItem('blackjack_session');
};
```

### Features
- ✅ Auto-save every action
- ✅ Restore on page reload
- ✅ Survive browser crash
- ✅ Clear after game complete
- ✅ Timestamp for validation

---

## Feature 4: Multiplayer Foundation (60 min)

### Architecture
```
WebSocket Server (FastAPI-WS)
├── Room Management
│   ├── Create room
│   ├── Join room
│   └── Leave room
├── State Synchronization
│   ├── Broadcast game state
│   ├── Sync player actions
│   └── Sync dealer actions
├── Turn Management
│   ├── Prevent simultaneous actions
│   ├── Queue actions
│   └── Enforce turn order
└── Reconnection Handling
    ├── Resume dropped players
    ├── Replay missed actions
    └── Sync state on reconnect
```

### Backend Implementation (40 min)
```python
# backend/websocket_server.py
from fastapi import WebSocket
from typing import Dict, Set

class GameRoom:
    def __init__(self, room_id: str):
        self.room_id = room_id
        self.players: Dict[str, WebSocket] = {}
        self.game_state = {}
        self.current_turn = None
    
    async def add_player(self, player_id: str, websocket: WebSocket):
        self.players[player_id] = websocket
        await self.broadcast({
            'type': 'player_joined',
            'player_id': player_id,
            'player_count': len(self.players)
        })
    
    async def broadcast(self, message: dict):
        for websocket in self.players.values():
            await websocket.send_json(message)
    
    async def handle_action(self, player_id: str, action: dict):
        if self.current_turn != player_id:
            return {'error': 'Not your turn'}
        
        # Process action
        result = await self.process_game_action(action)
        
        # Broadcast to all players
        await self.broadcast({
            'type': 'action_taken',
            'player_id': player_id,
            'action': action,
            'result': result
        })
        
        # Move to next player
        self.current_turn = self.get_next_player()

@app.websocket("/ws/room/{room_id}/{player_id}")
async def websocket_endpoint(websocket: WebSocket, room_id: str, player_id: str):
    await websocket.accept()
    
    room = get_or_create_room(room_id)
    await room.add_player(player_id, websocket)
    
    try:
        while True:
            data = await websocket.receive_json()
            await room.handle_action(player_id, data)
    except Exception as e:
        await room.remove_player(player_id)
```

### Frontend Implementation (20 min)
```typescript
// frontend/hooks/useMultiplayer.ts
export const useMultiplayer = (roomId: string, playerId: string) => {
  const [gameState, setGameState] = useState(null);
  const [players, setPlayers] = useState([]);
  const wsRef = useRef<WebSocket>(null);
  
  useEffect(() => {
    const ws = new WebSocket(
      `ws://localhost:8000/ws/room/${roomId}/${playerId}`
    );
    
    ws.onmessage = (event) => {
      const message = JSON.parse(event.data);
      
      switch (message.type) {
        case 'player_joined':
          setPlayers(prev => [...prev, message.player_id]);
          break;
        case 'action_taken':
          setGameState(message.result);
          break;
        case 'game_state':
          setGameState(message.state);
          break;
      }
    };
    
    wsRef.current = ws;
    return () => ws.close();
  }, [roomId, playerId]);
  
  const sendAction = (action: string) => {
    wsRef.current?.send(JSON.stringify({ action }));
  };
  
  return { gameState, players, sendAction };
};
```

---

## Testing Suite (45 min)

### Unit Tests (20 min)
```typescript
// frontend/components/__tests__/MultiHandTable.test.tsx
import { render, screen, fireEvent } from '@testing-library/react';
import { MultiHandTable } from '../MultiHandTable';

describe('MultiHandTable', () => {
  test('renders 3 hands', () => {
    render(<MultiHandTable />);
    expect(screen.getAllByText(/Hand \d/)).toHaveLength(3);
  });
  
  test('calculates hand total correctly', () => {
    // Test hand value calculation
    expect(calculateTotal(['A', '7'])).toBe(18);
    expect(calculateTotal(['A', 'A', '9'])).toBe(21);
  });
  
  test('detects blackjack', () => {
    expect(isBlackjack(['A', '10'])).toBe(true);
    expect(isBlackjack(['A', '7'])).toBe(false);
  });
  
  test('handles split action', async () => {
    render(<MultiHandTable />);
    const splitButton = screen.getByText('Split');
    fireEvent.click(splitButton);
    // Verify split state
  });
  
  test('handles insurance offer', async () => {
    render(<MultiHandTable dealerUpcard="A" />);
    const insuranceButton = screen.getByText('Insurance');
    expect(insuranceButton).toBeInTheDocument();
  });
});
```

### E2E Tests (25 min)
```typescript
// frontend/__tests__/e2e.spec.ts
import { test, expect } from '@playwright/test';

test('complete game flow', async ({ page }) => {
  await page.goto('http://localhost:5173');
  
  // Deal hands
  await page.click('button:has-text("Deal")');
  await expect(page.locator('.hand-card')).toHaveCount(3);
  
  // Play first hand
  await page.click('button:has-text("Hit")');
  await expect(page.locator('.hand-card:first-child')).toContainText('3 cards');
  
  // Stand
  await page.click('button:has-text("Stand")');
  
  // Play second hand
  await page.click('button:has-text("Split")');
  await expect(page.locator('.hand-card')).toHaveCount(4);
  
  // Verify results
  await expect(page.locator('.result-overlay')).toBeVisible();
});

test('split hands flow', async ({ page }) => {
  await page.goto('http://localhost:5173');
  
  // Deal hands with pair
  await page.click('button:has-text("Deal")');
  
  // Split
  await page.click('button:has-text("Split")');
  
  // Play hand A
  await page.click('button:has-text("Hit")');
  await page.click('button:has-text("Stand")');
  
  // Play hand B
  await page.click('button:has-text("Hit")');
  await page.click('button:has-text("Stand")');
  
  // Verify both hands resolved
  await expect(page.locator('.result-overlay')).toHaveCount(2);
});
```

---

## Animation Polish (30 min)

### Card Deal Animation
```css
@keyframes dealCard {
  0% {
    transform: translateY(-100px) rotateY(180deg);
    opacity: 0;
  }
  50% {
    transform: translateY(-50px) rotateY(90deg);
  }
  100% {
    transform: translateY(0) rotateY(0);
    opacity: 1;
  }
}

.card.dealing {
  animation: dealCard 0.6s cubic-bezier(0.34, 1.56, 0.64, 1);
}
```

### Chip Stack Animation
```css
@keyframes stackChips {
  0% {
    transform: translateY(-20px) scale(0.8);
    opacity: 0;
  }
  100% {
    transform: translateY(0) scale(1);
    opacity: 1;
  }
}

.chip-stack {
  animation: stackChips 0.4s ease-out;
}
```

### Win Celebration
```css
@keyframes winPulse {
  0%, 100% {
    box-shadow: 0 0 20px rgba(255, 215, 0, 0.3);
  }
  50% {
    box-shadow: 0 0 40px rgba(255, 215, 0, 0.8);
  }
}

.result-overlay.win {
  animation: winPulse 1s ease-in-out infinite;
}
```

---

## Production Deployment (30 min)

### Backend Deployment (Railway/Render)

**Dockerfile**
```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "$PORT"]
```

**Environment Variables**
```bash
ENVIRONMENT=production
CORS_ORIGINS=https://yourdomain.com
RATE_LIMIT_PER_MINUTE=60
LOG_LEVEL=info
DATABASE_URL=postgresql://...
REDIS_URL=redis://...
```

### Frontend Deployment (Vercel)

**vercel.json**
```json
{
  "buildCommand": "npm run build",
  "outputDirectory": "dist",
  "rewrites": [
    {
      "source": "/api/(.*)",
      "destination": "https://your-backend.com/api/$1"
    }
  ]
}
```

**Production API Client**
```typescript
export const API_BASE = import.meta.env.PROD
  ? 'https://blackjack-api.yourdomain.com'
  : 'http://localhost:8000';
```

---

## Monitoring & Analytics (15 min)

### Error Tracking (Sentry)
```typescript
import * as Sentry from '@sentry/react';

Sentry.init({
  dsn: import.meta.env.VITE_SENTRY_DSN,
  integrations: [Sentry.browserTracingIntegration()],
  tracesSampleRate: 0.1,
});
```

### Analytics Events
```typescript
trackEvent('game_started', { hands_count: 3 });
trackEvent('action_taken', { action: 'split', hand_value: 16 });
trackEvent('session_end', { balance_change: +50, duration_minutes: 15 });
trackEvent('error_occurred', { error_type: 'network', endpoint: '/api/...' });
```

---

## Execution Order

### Today (Next 4 Hours)
1. **Split Hands** (45 min) — Highest player value
2. **Unit Tests** (20 min) — Lock in functionality
3. **Insurance & Surrender** (30 min) — Complete gameplay
4. **Session Persistence** (30 min) — Offline support
5. **Animation Polish** (30 min) — UX enhancement
6. **Deploy to Staging** (30 min) — Get it live

### This Week
7. **E2E Tests** (25 min) — Full flow validation
8. **Multiplayer Foundation** (60 min) — Future-ready
9. **Production Monitoring** (15 min) — Error tracking
10. **Production Deployment** (30 min) — Go live

### Next Sprint
11. **Leaderboards** — Player rankings
12. **Player Accounts** — Persistent profiles
13. **Advanced Analytics** — Detailed statistics

---

## Success Metrics

### Functionality
- ✅ Split hands working correctly
- ✅ Insurance & surrender available
- ✅ Session persists across reloads
- ✅ All tests passing
- ✅ Animations smooth (60 FPS)

### Performance
- ✅ Page load < 2s
- ✅ Action response < 500ms
- ✅ No memory leaks
- ✅ Smooth animations

### Quality
- ✅ Test coverage > 80%
- ✅ Zero console errors
- ✅ Zero critical bugs
- ✅ WCAG AA compliant

---

## Risk Mitigation

| Risk | Mitigation |
|------|-----------|
| Split logic bugs | Comprehensive unit tests |
| State sync issues | LocalStorage validation |
| WebSocket failures | Graceful fallback to polling |
| Performance degradation | Performance monitoring |
| Deployment issues | Staging environment testing |

---

## Next Action

Ready to start Phase 3? Which feature would you like to tackle first?

**Recommended order**:
1. Split Hands (highest value, enables other features)
2. Unit Tests (lock in quality)
3. Insurance & Surrender (complete gameplay)
4. Session Persistence (offline support)

Or jump to any specific feature you prefer!

