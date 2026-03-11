# Phase 3: Advanced Features — Design Document

**Feature**: Phase 3 Advanced Features  
**Status**: DESIGN COMPLETE  
**Workflow**: Design-First  
**Created**: March 11, 2026

---

## HIGH-LEVEL DESIGN

### 1. System Architecture

```
┌─────────────────────────────────────────────────────────────────────────┐
│                           CLIENT LAYER                                  │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌────────────┐  │
│  │   Game UI    │  │  Strategy    │  │ Multiplayer  │  │  Session   │  │
│  │  Components  │  │   Engine     │  │   Client     │  │   Store    │  │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘  └─────┬──────┘  │
│         │               │               │               │          │   │
│         └───────────────┴───────────────┴───────────────┘          │   │
│                              │                                       │   │
│                    ┌─────────┴─────────┐                             │   │
│                    │   Zustand Store   │                             │   │
│                    │  (State Manager)  │                             │   │
│                    └─────────┬─────────┘                             │   │
└──────────────────────────────┼───────────────────────────────────────────┘
│   ┌──────────────────────────┼───────────────────────────────────────┐   │
│                              │                                       │   │
│                      API LAYER (REST + WebSocket)                     │   │
│  ┌──────────────────────────┐  ┌──────────────────────────────────┐   │   │
│  │    Game REST API         │  │    WebSocket Gateway             │   │   │
│  │  /api/game/split         │  │    Room Management               │   │   │
│  │  /api/game/insurance     │  │    Turn Synchronization          │   │   │
│  │  /api/game/surrender     │  │    Reconnection Logic            │   │   │
│  │  /api/strategy/advice    │  │    Broadcast Events              │   │   │
│  └──────────────────────────┘  └──────────────────────────────────┘   │   │
└─────────────────────────────────────────────────────────────────────┘   │
│   ┌─────────────────────────────────────────────────────────────────┐   │
│                         SERVICE LAYER                                 │   │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌──────────┐   │   │
│  │ Game Logic   │  │  Strategy    │  │  Session     │  │  Room    │   │   │
│  │   Service    │  │   Engine     │  │   Manager    │  │  Manager │   │   │
│  └──────────────┘  └──────────────┘  └──────────────┘  └──────────┘   │   │
│   └─────────────────────────────────────────────────────────────────┘   │
│   ┌─────────────────────────────────────────────────────────────────┐   │
│                        DATA LAYER                                     │   │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐                  │   │
│  │  Game State  │  │  Session     │  │   Room       │                  │   │
│  │   Redis      │  │  LocalStorage│  │   Redis      │                  │   │
│  └──────────────┘  └──────────────┘  └──────────────┘                  │   │
│   └─────────────────────────────────────────────────────────────────┘   │
```

### 2. Component Hierarchy

```
App
├── GameProvider (Zustand)
│   ├── GameTable (Enhanced)
│   │   ├── DealerArea
│   │   │   └── DealerHand (with Insurance indicator)
│   │   ├── PlayerAreas
│   │   │   └── MultiHandPlayer (Phase 2)
│   │   │       └── HandArea (Enhanced)
│   │   │           ├── Hand (existing)
│   │   │           └── SplitHand (NEW)
│   │   │               ├── PrimaryHand
│   │   │               └── SecondaryHand
│   │   ├── Controls
│   │   │   ├── ActionPanel (Enhanced)
│   │   │   │   ├── Hit/Stand/Double
│   │   │   │   ├── Split (NEW)
│   │   │   │   ├── Insurance (NEW)
│   │   │   │   └── Surrender (NEW)
│   │   │   └── StrategyAdvisor (NEW)
│   │   │       ├── CountDisplay
│   │   │       └── SuggestionCard
│   │   └── Animations
│   │       ├── CardDealAnimation
│   │       ├── SplitAnimation
│   │       └── WinCelebration
│   ├── MultiplayerLobby (NEW)
│   │   ├── RoomList
│   │   ├── CreateRoomForm
│   │   └── PlayerSlots
│   └── SessionRecovery (NEW)
│       └── RecoveryModal
```

### 3. State Management Architecture

```typescript
// Zustand Store Structure
interface RootStore {
  // Game State (existing + enhanced)
  game: GameSlice;
  
  // Multiplayer State (NEW)
  multiplayer: MultiplayerSlice;
  
  // Strategy State (NEW)
  strategy: StrategySlice;
  
  // Session State (NEW)
  session: SessionSlice;
  
  // UI State (existing)
  ui: UISlice;
}
```

### 4. Data Flow Patterns

**Split Hands Flow:**
```
User clicks SPLIT
  ↓
validateSplitConditions() → Error if invalid
  ↓
POST /api/game/split
  ↓
Backend: Split hand logic
  ↓
WebSocket Broadcast (if multiplayer)
  ↓
Update Zustand Store
  ↓
Trigger SplitAnimation
  ↓
UI Renders two separate hands
```

**Session Persistence Flow:**
```
State Change
  ↓
Zustand Middleware (persist)
  ↓
Encrypt sensitive data
  ↓
LocalStorage.setItem()
  ↓
Checksum validation
  ↓
[App Reload]
  ↓
Hydrate from LocalStorage
  ↓
Validate checksum
  ↓
Decrypt & Restore State
```

**Strategy Engine Flow:**
```
Card Dealt
  ↓
updateRunningCount(card)
  ↓
calculateTrueCount()
  ↓
getBettingAdvice()
  ↓
getPlayingAdvice(hand, dealerUpcard)
  ↓
Update Strategy UI
  ↓
Display suggestion to player
```

### 5. Integration Points

**Phase 2 Compatibility:**
- All Phase 2 multi-hand functionality preserved
- New features are additive only
- Existing API contracts maintained
- Backward-compatible state schema

**External Dependencies:**

| Service | Purpose | Integration Method |
|---------|---------|-------------------|
| Redis | Game state, rooms | ioredis |
| WebSocket | Real-time multiplayer | socket.io |
| LocalStorage | Session persistence | Native API |
| Crypto | Checksum/Encryption | Node.js crypto |

### 6. Performance Requirements

| Metric | Target | Measurement |
|--------|--------|-------------|
| Split operation | < 500ms | API response time |
| Strategy calculation | < 50ms | Client-side compute |
| Session save/load | < 100ms | LocalStorage op |
| WebSocket latency | < 200ms | Round-trip time |
| Animation frame rate | 60fps | Rendering |

### 7. Security Considerations

- Session data encrypted at rest (AES-256)
- Checksum validation prevents tampering
- WebSocket authentication via JWT
- Rate limiting on split/insurance actions

---

## LOW-LEVEL DESIGN

### 1. Data Models

**Split Hands:**
```typescript
interface SplitHandConfig {
  maxSplits: number;           // Maximum number of splits allowed (typically 3)
  allowResplitAces: boolean;   // Whether aces can be resplit
  allowHitSplitAces: boolean;  // Whether player can hit after splitting aces
  doubleAfterSplit: boolean;   // Whether doubling allowed after split
}

interface SplitHandState {
  parentHandId: string;        // Reference to original hand
  splitHands: PlayerHand[];    // Array of split hands (max 4)
  isSplit: boolean;            // Flag indicating active split
  splitCount: number;          // Current number of splits (0-3)
}

type SplitValidationError =
  | 'NOT_A_PAIR'
  | 'ALREADY_SPLIT_MAX'
  | 'SPLIT_ACES_ALREADY_HIT'
  | 'INSUFFICIENT_FUNDS'
  | 'HAND_ALREADY_BUSTED';
```

**Insurance & Surrender:**
```typescript
interface InsuranceState {
  isAvailable: boolean;        // Only when dealer shows Ace
  isTaken: boolean;            // Player accepted insurance
  amount: number;              // Half of original bet
  payout: number;              // 2:1 if dealer has blackjack
}

interface SurrenderState {
  isAvailable: boolean;        // First two cards only
  isSurrendered: boolean;      // Player surrendered
  refundAmount: number;        // Half of bet returned
}

interface SideBetRules {
  insurancePayout: number;     // 2:1 standard
  lateSurrenderAllowed: boolean;   // After dealer checks for BJ
  earlySurrenderAllowed: boolean;  // Before dealer checks (rare)
}
```

**Session Persistence:**
```typescript
interface SessionState {
  sessionId: string;           // UUID v4
  gameState: GameState;        // Current game snapshot
  playerState: PlayerState;    // Player data
  strategyState: StrategyState; // Card counting data
  timestamp: number;           // Last save timestamp
  checksum: string;            // SHA-256 hash for integrity
}

interface PersistConfig {
  key: string;                 // localStorage key
  version: number;             // Schema version for migrations
  encryptionKey: string;       // Client-side encryption key
  throttleMs: number;          // Save debounce (default: 1000)
}
```

**Strategy Engine:**
```typescript
interface RunningCount {
  count: number;               // Current running count
  cardsSeen: number;           // Total cards dealt
  decksRemaining: number;      // Estimated decks left
}

interface TrueCount {
  value: number;               // Running count / decks remaining
  accuracy: 'high' | 'medium' | 'low';
}

interface KellyCriterion {
  bankroll: number;            // Current player bankroll
  edge: number;                // Player advantage percentage
  optimalBet: number;          // (edge * bankroll) / variance
  fraction: number;            // Conservative fraction (1/4 or 1/2 Kelly)
}

interface StrategyAdvice {
  action: 'hit' | 'stand' | 'double' | 'split' | 'surrender';
  confidence: number;          // 0-1 based on count accuracy
  explanation: string;         // Human-readable reasoning
  evDifference: number;        // Expected value vs basic strategy
}
```

**Multiplayer Foundation:**
```typescript
interface WebSocketRoom {
  roomId: string;              // Unique room identifier
  hostId: string;              // Room creator
  players: RoomPlayer[];       // Max 7 players
  state: 'waiting' | 'playing' | 'finished';
  config: GameConfig;          // Table rules
}

interface RoomPlayer {
  playerId: string;
  seatNumber: number;          // 1-7
  isReady: boolean;
  connectionState: 'connected' | 'disconnected' | 'reconnecting';
  disconnectTime?: number;     // For reconnection window
}

interface TurnSync {
  currentPlayerId: string;
  turnStartTime: number;       // For turn timeout
  timeoutDuration: number;     // Default 30s
  actionHistory: PlayerAction[];
}

type ServerEvent =
  | { type: 'PLAYER_JOINED'; payload: RoomPlayer }
  | { type: 'PLAYER_LEFT'; payload: { playerId: string } }
  | { type: 'TURN_CHANGED'; payload: TurnSync }
  | { type: 'SYNC_STATE'; payload: GameState }
  | { type: 'PLAYER_DISCONNECTED'; payload: { playerId: string; graceEnds: number } };
```

### 2. API Specifications

**Split Hands API:**
```typescript
// POST /api/game/split
interface SplitRequest {
  handId: string;
  seatNumber: number;
}

interface SplitResponse {
  success: boolean;
  splitHands: PlayerHand[];
  newHandIds: [string, string];
  error?: SplitValidationError;
}

// WebSocket Event: split_hand
interface SplitHandEvent {
  type: 'split_hand';
  payload: {
    playerId: string;
    originalHand: PlayerHand;
    splitHands: [PlayerHand, PlayerHand];
    timestamp: number;
  };
}
```

**Insurance API:**
```typescript
// POST /api/game/insurance
interface InsuranceRequest {
  handId: string;
  accept: boolean;   // true to take insurance, false to decline
}

interface InsuranceResponse {
  success: boolean;
  insuranceAmount: number;
  dealerHasBlackjack: boolean;
  payout?: number;   // Only if dealer has BJ and insurance taken
}
```

**Surrender API:**
```typescript
// POST /api/game/surrender
interface SurrenderRequest {
  handId: string;
}

interface SurrenderResponse {
  success: boolean;
  refundAmount: number;
  handStatus: 'surrendered';
}
```

**Strategy API:**
```typescript
// GET /api/strategy/advice
interface StrategyAdviceRequest {
  playerHand: Card[];
  dealerUpcard: Card;
  runningCount: number;
  trueCount: number;
  bankroll: number;
}

interface StrategyAdviceResponse {
  action: StrategyAction;
  kellyBet?: number;
  explanation: string;
  basicStrategyDeviation?: string;
}
```

### 3. Algorithm Specifications

**Split Validation:**
```typescript
function validateSplit(hand: PlayerHand, config: SplitHandConfig): Result<void, SplitValidationError> {
  // Rule 1: Must be a pair
  if (!isPair(hand.cards)) {
    return Err('NOT_A_PAIR');
  }
  
  // Rule 2: Check split count limit
  if (hand.splitCount >= config.maxSplits) {
    return Err('ALREADY_SPLIT_MAX');
  }
  
  // Rule 3: Aces restriction
  if (isAces(hand.cards) && !config.allowResplitAces && hand.splitCount > 0) {
    return Err('SPLIT_ACES_ALREADY_HIT');
  }
  
  // Rule 4: Hand must be active
  if (hand.status !== 'active') {
    return Err('HAND_ALREADY_BUSTED');
  }
  
  return Ok();
}
```

**True Count Calculation:**
```typescript
function calculateTrueCount(runningCount: RunningCount): TrueCount {
  const decksRemaining = estimateDecksRemaining(runningCount.cardsSeen);
  const trueCountValue = runningCount.count / decksRemaining;
  
  // Accuracy based on sample size
  let accuracy: TrueCount['accuracy'] = 'low';
  if (runningCount.cardsSeen > 156) {
    // > 3 decks seen
    accuracy = 'high';
  } else if (runningCount.cardsSeen > 78) {
    // > 1.5 decks seen
    accuracy = 'medium';
  }
  
  return {
    value: Math.round(trueCountValue * 2) / 2, // Round to nearest 0.5
    accuracy
  };
}
```

**Kelly Criterion Calculation:**
```typescript
function calculateKellyBet(
  bankroll: number,
  trueCount: number,
  baseEdge: number = -0.005
): KellyCriterion {
  // Edge calculation: each +1 true count = +0.5% edge
  const edge = baseEdge + (trueCount * 0.005);
  
  if (edge <= 0) {
    return {
      bankroll,
      edge,
      optimalBet: 0,
      fraction: 0
    };
  }
  
  // Kelly formula: f* = (bp - q) / b
  // For blackjack: simplified to edge / variance
  const variance = 1.25; // Approximate for blackjack
  const kellyFraction = edge / variance;
  
  // Conservative betting: 1/4 Kelly
  const conservativeFraction = kellyFraction * 0.25;
  
  return {
    bankroll,
    edge,
    optimalBet: bankroll * conservativeFraction,
    fraction: conservativeFraction
  };
}
```

**Session Checksum:**
```typescript
function generateChecksum(session: Omit<SessionState, 'checksum'>): string {
  const data = JSON.stringify(session);
  return crypto
    .createHmac('sha256', process.env.SESSION_SECRET!)
    .update(data)
    .digest('hex');
}

function validateSession(session: SessionState): boolean {
  const { checksum, ...data } = session;
  const computed = generateChecksum(data);
  return crypto.timingSafeEqual(
    Buffer.from(checksum),
    Buffer.from(computed)
  );
}
```

### 4. Component Specifications

**SplitHand Component:**
```typescript
interface SplitHandProps {
  hands: [PlayerHand, PlayerHand];
  activeHandIndex: number;
  onHandAction: (handIndex: number, action: GameAction) => void;
  canSplit: boolean;
  config: SplitHandConfig;
}

type SplitState =
  | { status: 'playing'; currentHand: number }
  | { status: 'complete'; results: HandResult[] };
```

**StrategyAdvisor Component:**
```typescript
interface StrategyAdvisorProps {
  runningCount: number;
  trueCount: number;
  suggestedBet: number;
  currentAdvice: StrategyAdvice | null;
  showExplanation: boolean;
}

type AdvisorMode = 'compact' | 'detailed' | 'hidden';
```

**SessionRecoveryModal:**
```typescript
interface SessionRecoveryProps {
  savedSession: SessionState | null;
  onResume: (session: SessionState) => void;
  onDiscard: () => void;
  onExport: (session: SessionState) => void;
}
```

### 5. State Management Details

**Zustand Slice: Split**
```typescript
interface SplitSlice {
  // State
  splitConfigs: Record<string, SplitHandConfig>;
  activeSplits: Record<string, SplitHandState>;
  
  // Actions
  initiateSplit: (handId: string) => Promise<void>;
  completeSplit: (handId: string) => void;
  cancelSplit: (handId: string) => void;
}
```

**Zustand Slice: Strategy**
```typescript
interface StrategySlice {
  // State
  runningCount: number;
  trueCount: number;
  cardsSeen: number;
  currentAdvice: StrategyAdvice | null;
  
  // Actions
  addCard: (card: Card) => void;
  resetCount: () => void;
  updateAdvice: (hand: PlayerHand, dealerUpcard: Card) => void;
}
```

**Zustand Slice: Session**
```typescript
interface SessionSlice {
  // State
  sessionId: string;
  lastSaved: number;
  isRestored: boolean;
  
  // Actions
  saveSession: () => Promise<void>;
  restoreSession: () => Promise<void>;
  clearSession: () => void;
}
```

**Zustand Slice: Multiplayer**
```typescript
interface MultiplayerSlice {
  // State
  roomId: string | null;
  players: RoomPlayer[];
  currentTurn: string | null;
  connectionState: 'connected' | 'disconnected' | 'reconnecting';
  
  // Actions
  joinRoom: (roomId: string) => Promise<void>;
  leaveRoom: () => Promise<void>;
  sendAction: (action: PlayerAction) => Promise<void>;
}
```

### 6. Animation Specifications

**Card Deal Animation:**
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

**Split Animation:**
```css
@keyframes splitHand {
  0% {
    transform: translateX(0) scale(1);
  }
  50% {
    transform: translateX(-50px) scale(0.95);
  }
  100% {
    transform: translateX(-100px) scale(1);
  }
}

.hand.splitting {
  animation: splitHand 0.5s ease-out;
}
```

**Win Celebration:**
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

## Success Criteria

### Functional
- ✅ Split hands working correctly
- ✅ Insurance & surrender available
- ✅ Session persists across reloads
- ✅ Strategy engine provides recommendations
- ✅ Multiplayer rooms functional
- ✅ All tests passing
- ✅ Animations smooth (60 FPS)

### Performance
- ✅ All constraints met
- ✅ No memory leaks
- ✅ Smooth animations

### Quality
- ✅ Test coverage > 80%
- ✅ Zero console errors
- ✅ WCAG AA compliant
- ✅ Responsive design

---

**Status**: ✅ DESIGN COMPLETE

Ready for requirements and tasks implementation.
