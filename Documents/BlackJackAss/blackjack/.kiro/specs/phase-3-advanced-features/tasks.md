# Phase 3: Advanced Features — Implementation Tasks

**Feature**: Phase 3 Advanced Features  
**Status**: READY FOR IMPLEMENTATION  
**Workflow**: Design-First  
**Created**: March 11, 2026

---

## Overview

This document contains the complete implementation plan for Phase 3 Advanced Features. Tasks are organized by feature area and build incrementally, with each task referencing specific requirements and design properties. All tasks are designed to be executed sequentially by a code-generation LLM, with each step building on previous work.

**Implementation Language**: TypeScript (Frontend) + Python (Backend)

---

## Task Organization

1. **Split Hands Implementation** (Tasks 1-4)
2. **Insurance & Surrender** (Tasks 5-7)
3. **Session Persistence** (Tasks 8-10)
4. **Strategy Engine** (Tasks 11-14)
5. **Multiplayer Foundation** (Tasks 15-18)
6. **Testing Suite** (Tasks 19-21)
7. **Animation Polish** (Tasks 22-24)
8. **Production Deployment** (Tasks 25-27)

---

## Tasks

### Feature Area 1: Split Hands Implementation

- [x] 1. Set up split hands backend infrastructure
  - Create `backend/split_hands.py` with `SplitRequest`, `SplitResponse`, and `Hand` data models
  - Implement `handle_split()` function that validates pairs and creates split hands
  - Add split endpoint to `backend/phase3_api.py`: `POST /api/phase3/sessions/{sessionId}/split`
  - Implement pair validation logic (check for equal rank)
  - Implement Ace split restrictions (1 card each, no resplit)
  - Implement resplit limit logic (max 3 times, 4 hands total)
  - _Requirements: 1.1, 1.2, 1.3, 1.4, 1.5_

- [ ]* 1.1 Write property tests for split hands logic
  - **Property 1: Split preserves bet amount** - Each split hand receives bet equal to original
  - **Validates: Requirement 1.5**
  - **Property 2: Ace splits are restricted** - Ace splits cannot resplit and get only 1 card
  - **Validates: Requirement 1.3**
  - **Property 3: Resplit limit enforced** - Cannot create more than 4 hands from splits
  - **Validates: Requirement 1.4**

- [x] 2. Implement split hands frontend UI components
  - Create `frontend/src/components/SplitHandsUI.tsx` component
  - Add "Split" button to action panel (visible only when hand is a pair)
  - Implement hand layout to display multiple split hands side-by-side
  - Add visual indicators for which hand is currently active
  - Add hand counter (e.g., "Hand 1 of 3")
  - Wire Split button to backend API call
  - _Requirements: 1.1, 1.2, 1.5_

- [x]* 2.1 Write unit tests for split hands UI
  - Test Split button appears only for pairs
  - Test Split button disabled for Ace splits after first split
  - Test hand layout displays correct number of hands
  - Test active hand indicator updates correctly
  - _Requirements: 1.1, 1.2_

- [x] 3. Implement sequential hand playing logic
  - Create `backend/hand_sequencer.py` with `HandSequencer` class
  - Implement `get_current_hand()` to return the active hand
  - Implement `advance_to_next_hand()` to move to next unplayed hand
  - Implement `all_hands_complete()` to check if all hands are finished
  - Add hand sequencing to game state management
  - Update game phase logic to handle sequential play
  - _Requirements: 1.6, 1.7, 1.8_

- [ ]* 3.1 Write property tests for hand sequencing
  - **Property 4: Sequential play order maintained** - Hands are played left to right
  - **Validates: Requirement 1.6**
  - **Property 5: Completion detection accurate** - All hands complete only when all are finished
  - **Validates: Requirement 1.8**

- [x] 4. Integrate split hands with existing game flow
  - Update `MultiHandTable.tsx` to use new `SplitHandsUI` component
  - Modify game state to track split hands and current hand index
  - Update action handlers (hit, stand, double) to work with split hands
  - Ensure dealer turn only starts after all hands complete
  - Test split operation completes within 500ms performance constraint
  - _Requirements: 1.1, 1.2, 1.6, 1.7, 1.8_

- [x]* 4.1 Write integration tests for split hands workflow
  - Test complete split workflow (deal pair → split → play hand A → play hand B → dealer turn)
  - Test performance constraint (split < 500ms)
  - Test resplit workflow (split → split again → play all hands)
  - Test Ace split restrictions (no resplit, 1 card each)
  - _Requirements: 1.1-1.8_

---

### Feature Area 2: Insurance & Surrender

- [x] 5. Implement insurance backend logic
  - Create `backend/insurance.py` with `InsuranceOffer` and `InsuranceResult` models
  - Implement `offer_insurance()` function (only when dealer shows Ace)
  - Implement `process_insurance()` function (2:1 payout if dealer has blackjack)
  - Add insurance endpoint to `backend/phase3_api.py`: `POST /api/phase3/sessions/{sessionId}/insurance`
  - Validate insurance amount (max 50% of original bet)
  - Deduct insurance amount from player balance
  - Calculate payout based on dealer's hole card
  - _Requirements: 2.1, 2.2, 2.3, 2.4, 2.5, 2.6, 2.7_

- [ ]* 5.1 Write property tests for insurance logic
  - **Property 6: Insurance payout is 2:1 when dealer has blackjack** - Payout = insurance_amount * 2
  - **Validates: Requirement 2.4**
  - **Property 7: Insurance is forfeited when dealer no blackjack** - Payout = 0
  - **Validates: Requirement 2.5**
  - **Property 8: Insurance amount never exceeds 50% of bet** - Insurance ≤ original_bet * 0.5
  - **Validates: Requirement 2.2**

- [x] 6. Implement surrender backend logic
  - Create `backend/surrender.py` with `SurrenderRequest` and `SurrenderResult` models
  - Implement `can_surrender()` function (only on first action with 2 cards)
  - Implement `process_surrender()` function (return 50% of bet)
  - Add surrender endpoint to `backend/phase3_api.py`: `POST /api/phase3/sessions/{sessionId}/surrender`
  - Track action history to prevent surrender after other actions
  - Deduct original bet and return 50% to player
  - Mark hand as surrendered and remove from active play
  - _Requirements: 3.1, 3.2, 3.3, 3.4, 3.5_

- [ ]* 6.1 Write property tests for surrender logic
  - **Property 9: Surrender returns exactly 50% of bet** - Payout = original_bet * 0.5
  - **Validates: Requirement 3.2**
  - **Property 10: Surrender only available on first action** - Cannot surrender after hit/stand/split/double
  - **Validates: Requirement 3.4**

- [x] 7. Implement insurance & surrender UI components
  - Create `frontend/src/components/InsurancePanel.tsx` component
  - Create `frontend/src/components/SurrenderButton.tsx` component
  - Add insurance offer display (max amount, odds explanation)
  - Add insurance accept/decline buttons
  - Add surrender button to action panel (visible only on first action)
  - Disable surrender button after any other action
  - Wire buttons to backend API calls
  - Display results (payout amount, hand status)
  - _Requirements: 2.1, 2.6, 3.1, 3.3, 3.5_

- [ ]* 7.1 Write unit tests for insurance & surrender UI
  - Test insurance panel appears only when dealer shows Ace
  - Test insurance amount calculated correctly (50% of bet)
  - Test surrender button appears only on first action
  - Test surrender button disabled after hit/stand/split/double
  - Test payout amounts displayed correctly
  - _Requirements: 2.1, 2.6, 3.1, 3.3_

---

### Feature Area 3: Session Persistence

- [x] 8. Set up Zustand store with persistence middleware
  - Install `zustand` and `zustand/middleware` packages
  - Create `frontend/src/store/gameStore.ts` with Zustand store
  - Define `GameState` interface with all game state properties
  - Implement store actions: `updateBalance()`, `updateHands()`, `updateDealerCards()`, `updateGamePhase()`
  - Add `persist` middleware with `localStorage` storage
  - Configure persistence to save: sessionId, playerBalance, currentHands, dealerCards, gamePhase, lastSaved, checksum
  - Implement `saveSession()` action to manually trigger save
  - Implement `restoreSession()` action to restore from localStorage
  - Implement `clearSession()` action to clear persisted data
  - _Requirements: 4.1, 4.2, 4.3, 4.4, 4.5, 4.6, 4.7, 4.8_

- [ ]* 8.1 Write property tests for Zustand store
  - **Property 11: Store persists to localStorage on every action** - State saved within 100ms of action
  - **Validates: Requirement 4.1**
  - **Property 12: Restored state matches saved state** - Round-trip consistency
  - **Validates: Requirement 4.2**

- [x] 9. Implement session validation and checksum logic
  - Create `frontend/src/utils/sessionValidator.ts` with validation functions
  - Implement `calculateChecksum()` using SHA-256 hash
  - Implement `validateChecksum()` to verify session integrity
  - Implement `validateTimestamp()` (reject if > 24 hours old)
  - Implement `validateBalance()` (reject if outside 0-1,000,000 range)
  - Implement `validateHandState()` to check hand consistency
  - Create `validateRestoredState()` that runs all validations
  - Integrate validation into `restoreSession()` action
  - Discard invalid sessions and start new game
  - _Requirements: 4.3, 4.4, 4.5, 4.6_

- [ ]* 9.1 Write property tests for session validation
  - **Property 13: Invalid checksum rejects session** - Corrupted sessions not restored
  - **Validates: Requirement 4.4**
  - **Property 14: Expired sessions rejected** - Sessions > 24h old discarded
  - **Validates: Requirement 4.5**
  - **Property 15: Invalid balance rejects session** - Balance outside valid range discarded
  - **Validates: Requirement 4.6**

- [ ] 10. Integrate session persistence with game flow
  - Update `App.tsx` to call `restoreSession()` on mount
  - Update all game actions to trigger store updates (which auto-save)
  - Update game completion to call `clearSession()`
  - Update "New Game" button to call `clearSession()`
  - Test session save completes within 100ms performance constraint
  - Verify session survives page reload in browser
  - _Requirements: 4.1, 4.2, 4.7, 4.8_

- [ ]* 10.1 Write integration tests for session persistence
  - Test session saves after each action
  - Test session restores correctly after page reload
  - Test invalid session discarded and new game started
  - Test expired session discarded
  - Test performance constraint (save < 100ms)
  - _Requirements: 4.1-4.8_

---

### Feature Area 4: Strategy Engine

- [-] 11. Implement Hi-Lo card counter
  - Create `frontend/src/strategy/hiLoCounter.ts` with `HiLoCounter` class
  - Implement `addCard()` method (increment for 2-6, decrement for 10-A, no change for 7-9)
  - Implement `getRunningCount()` to return current running count
  - Implement `getTrueCount()` to calculate true count (running count / decks remaining)
  - Implement `reset()` to reset counter for new shoe
  - Implement `getCountStatus()` to return player/dealer advantage indicator
  - Track cards seen to estimate decks remaining
  - _Requirements: 6.1, 6.2, 6.3, 6.4, 6.5, 6.6_

- [ ]* 11.1 Write property tests for Hi-Lo counter
  - **Property 16: Running count increments for low cards** - 2-6 increment by 1
  - **Validates: Requirement 6.1**
  - **Property 17: Running count decrements for high cards** - 10-A decrement by 1
  - **Validates: Requirement 6.1**
  - **Property 18: True count calculated correctly** - True count = running count / decks remaining
  - **Validates: Requirement 6.2**
  - **Property 19: Counter resets on new shoe** - Running count = 0 after reset
  - **Validates: Requirement 6.3**

- [x] 12. Implement Kelly Criterion betting calculator
  - Create `frontend/src/strategy/kellyCriterion.ts` with `calculateKellyBet()` function
  - Implement Kelly formula: f = (bp - q) / b
  - Calculate win probability from true count (true count +1 ≈ 0.5% player advantage)
  - Ensure recommended bet ≥ base unit
  - Ensure recommended bet ≤ player's current balance
  - Return `BettingRecommendation` with: baseUnit, recommendedBet, trueCount, winProbability
  - _Requirements: 7.1, 7.2, 7.3, 7.4, 7.5_

- [ ]* 12.1 Write property tests for Kelly Criterion
  - **Property 20: Kelly bet respects minimum base unit** - Recommended bet ≥ base unit
  - **Validates: Requirement 7.3**
  - **Property 21: Kelly bet respects bankroll limit** - Recommended bet ≤ player balance
  - **Validates: Requirement 7.4**
  - **Property 22: Win probability increases with true count** - Higher count = higher probability
  - **Validates: Requirement 7.2**

- [x] 13. Implement strategy recommendation engine
  - Create `frontend/src/strategy/strategyRecommendation.ts` with `getStrategyRecommendation()` function
  - Integrate with existing `basicStrategy.ts` from Phase 2
  - Get basic strategy decision (hit/stand/split/double/surrender/insurance)
  - Adjust decision based on Hi-Lo true count
  - Calculate confidence level (0-1 scale)
  - Calculate expected value of recommended action
  - Return `StrategyRecommendation` with: action, confidence, expectedValue, explanation, countAdjustment
  - _Requirements: 5.1, 5.2, 5.3, 5.4, 5.5, 5.6, 5.7_

- [ ]* 13.1 Write property tests for strategy recommendations
  - **Property 23: Soft hand uses soft strategy tables** - Ace counted as 11 uses soft table
  - **Validates: Requirement 5.5**
  - **Property 24: Hard hand uses hard strategy tables** - No Ace or Ace as 1 uses hard table
  - **Validates: Requirement 5.6**
  - **Property 25: Pair uses pair splitting tables** - Pairs use pair split table
  - **Validates: Requirement 5.7**

- [x] 14. Create strategy recommendation UI component
  - Create `frontend/src/components/StrategyPanel.tsx` component
  - Display current Hi-Lo count (running and true count)
  - Display strategy recommendation (action, confidence, expected value)
  - Display betting recommendation (base unit, recommended bet, win probability)
  - Add visual indicators for count status (player advantage, dealer advantage, neutral)
  - Add explanation text for recommendation
  - Update in real-time as cards are dealt
  - Integrate with `MultiHandTable.tsx`
  - Test strategy calculation completes within 50ms performance constraint
  - _Requirements: 5.1, 5.2, 5.3, 5.4, 6.1-6.6, 7.1-7.5_

- [ ]* 14.1 Write integration tests for strategy engine
  - Test Hi-Lo counter updates correctly as cards dealt
  - Test Kelly Criterion bet calculated correctly
  - Test strategy recommendation updates in real-time
  - Test performance constraint (strategy calc < 50ms)
  - Test count adjustments applied correctly
  - _Requirements: 5.1-5.7, 6.1-6.6, 7.1-7.5_

---

### Feature Area 5: Multiplayer Foundation

- [ ] 15. Set up WebSocket server infrastructure
  - Create `backend/websocket_server.py` with WebSocket connection handling
  - Create `backend/game_room.py` with `GameRoom` class
  - Implement room creation with unique room ID generation
  - Implement player addition to room
  - Implement player removal from room
  - Implement room deletion when empty
  - Create WebSocket message protocol with types: player_joined, action_taken, game_state, error
  - Implement message broadcasting to all players in room
  - Add WebSocket endpoint to `backend/phase3_api.py`: `GET /ws/room/{roomId}/{playerId}`
  - _Requirements: 8.1, 8.2, 8.3, 8.4, 8.5, 8.6_

- [ ]* 15.1 Write property tests for WebSocket server
  - **Property 26: Room created with unique ID** - Each room has distinct ID
  - **Validates: Requirement 8.2**
  - **Property 27: Player joined message broadcast to all** - All players receive notification
  - **Validates: Requirement 8.3**
  - **Property 28: Room deleted when empty** - Empty rooms removed from server
  - **Validates: Requirement 8.6**

- [ ] 16. Implement turn synchronization logic
  - Create `backend/turn_manager.py` with `TurnManager` class
  - Implement turn order enforcement (only one player acts at a time)
  - Implement action validation (check if player's turn)
  - Implement turn advancement (move to next player)
  - Implement action processing and state update
  - Broadcast updated game state to all players
  - Handle concurrent action attempts (reject if not player's turn)
  - _Requirements: 9.1, 9.2, 9.3, 9.4, 9.5, 9.6_

- [ ]* 16.1 Write property tests for turn synchronization
  - **Property 29: Only current player can act** - Non-current player actions rejected
  - **Validates: Requirement 9.5**
  - **Property 30: Turn advances after action** - Next player becomes current
  - **Validates: Requirement 9.6**
  - **Property 31: Game state consistent across clients** - All clients see same state
  - **Validates: Requirement 9.4**

- [ ] 17. Implement reconnection handling
  - Create `frontend/src/hooks/useMultiplayer.ts` with WebSocket connection management
  - Implement exponential backoff reconnection (1s, 2s, 4s, 8s, 16s)
  - Implement max 5 reconnection attempts
  - Reset attempt counter on successful reconnection
  - Request full game state from server on reconnect
  - Replay missed actions from action queue
  - Display "Reconnecting..." indicator during reconnection attempts
  - Display error message after max attempts exceeded
  - Offer to start new game after connection failure
  - _Requirements: 10.1, 10.2, 10.3, 10.4, 10.5, 10.6, 10.7_

- [ ]* 17.1 Write property tests for reconnection handling
  - **Property 32: Reconnection attempts use exponential backoff** - Delays: 1s, 2s, 4s, 8s, 16s
  - **Validates: Requirement 10.1**
  - **Property 33: Max 5 reconnection attempts enforced** - Stops after 5 attempts
  - **Validates: Requirement 10.2**
  - **Property 34: Attempt counter resets on success** - Successful reconnect resets counter
  - **Validates: Requirement 10.3**

- [ ] 18. Integrate multiplayer with game flow
  - Create `frontend/src/components/MultiplayerLobby.tsx` component
  - Create `frontend/src/components/RoomList.tsx` component
  - Create `frontend/src/components/PlayerList.tsx` component
  - Implement room creation UI
  - Implement room joining UI
  - Implement room leaving UI
  - Update `App.tsx` to include multiplayer lobby
  - Wire multiplayer actions to backend WebSocket
  - Sync game state across all players in room
  - Test WebSocket message delivery within 200ms performance constraint
  - _Requirements: 8.1-8.6, 9.1-9.6, 10.1-10.7_

- [ ]* 18.1 Write integration tests for multiplayer workflow
  - Test room creation and joining
  - Test player list updates when players join/leave
  - Test turn synchronization across multiple players
  - Test action broadcast to all players
  - Test reconnection workflow
  - Test performance constraint (WebSocket < 200ms)
  - _Requirements: 8.1-8.6, 9.1-9.6, 10.1-10.7_

---

### Feature Area 6: Testing Suite

- [ ] 19. Write comprehensive unit tests
  - Create `frontend/src/__tests__/splitHands.test.ts` for split hands logic
  - Create `frontend/src/__tests__/insurance.test.ts` for insurance logic
  - Create `frontend/src/__tests__/surrender.test.ts` for surrender logic
  - Create `frontend/src/__tests__/sessionPersistence.test.ts` for session persistence
  - Create `frontend/src/__tests__/hiLoCounter.test.ts` for Hi-Lo counter
  - Create `frontend/src/__tests__/kellyCriterion.test.ts` for Kelly Criterion
  - Create `backend/tests/test_split_hands.py` for backend split logic
  - Create `backend/tests/test_insurance.py` for backend insurance logic
  - Create `backend/tests/test_surrender.py` for backend surrender logic
  - Create `backend/tests/test_websocket.py` for WebSocket message handling
  - Ensure all unit tests pass
  - _Requirements: 11.1, 11.2, 11.3, 11.4, 11.5, 11.6, 11.7, 11.8_

- [ ]* 19.1 Write unit test coverage report
  - Run test coverage analysis
  - Verify coverage exceeds 80% of codebase
  - Identify any uncovered code paths
  - Add tests for uncovered paths if needed
  - _Requirements: 11 (Coverage Requirement)_

- [ ] 20. Write end-to-end tests
  - Create `frontend/e2e/splitHands.e2e.ts` for complete split workflow
  - Create `frontend/e2e/insurance.e2e.ts` for complete insurance workflow
  - Create `frontend/e2e/surrender.e2e.ts` for complete surrender workflow
  - Create `frontend/e2e/sessionPersistence.e2e.ts` for session reload workflow
  - Create `frontend/e2e/multiplayer.e2e.ts` for room creation and join workflow
  - Create `frontend/e2e/turnSync.e2e.ts` for turn synchronization workflow
  - Ensure all E2E tests pass
  - _Requirements: 12.1, 12.2, 12.3, 12.4, 12.5, 12.6, 12.7_

- [ ]* 20.1 Write E2E test execution report
  - Run all E2E tests
  - Verify 100% test success rate
  - Document any flaky tests
  - _Requirements: 12 (All E2E tests)_

- [ ] 21. Checkpoint - Ensure all tests pass
  - Run full test suite (unit + E2E)
  - Verify all tests pass
  - Check test coverage > 80%
  - Verify no console errors
  - Ask the user if questions arise

---

### Feature Area 7: Animation Polish

- [ ] 22. Implement card dealing animations
  - Create `frontend/src/styles/cardAnimations.css` with animation definitions
  - Implement `dealCard` keyframe animation (3D rotation + translation)
  - Implement `dealCard` animation class with 600ms duration
  - Implement staggered animation delays for multiple cards
  - Update `Card.tsx` component to apply animation class
  - Test animations maintain 60 FPS
  - _Requirements: 13.1, 13.2, 13.3, 13.4, 13.5_

- [ ]* 22.1 Write animation performance tests
  - Test card animations maintain 60 FPS
  - Verify animation completes within 600ms
  - Check for animation jank or stuttering
  - _Requirements: 13 (Performance Constraint)_

- [ ] 23. Implement split hand animations
  - Create `splitAnimation` keyframe animation (horizontal translation)
  - Implement `splitAnimation` animation class with 500ms duration
  - Update `SplitHandsUI.tsx` to apply animation on split
  - Use ease-out easing function
  - Test animations maintain 60 FPS
  - _Requirements: 14.1, 14.2, 14.3, 14.4_

- [ ]* 23.1 Write split animation performance tests
  - Test split animations maintain 60 FPS
  - Verify animation completes within 500ms
  - _Requirements: 14 (Performance Constraint)_

- [ ] 24. Implement win celebration animations
  - Create `winPulse` keyframe animation (pulsing glow effect)
  - Implement `winPulse` animation class with 1s duration, infinite loop
  - Create "WIN" message overlay component
  - Update result display to show celebration animation
  - Use gold/yellow colors (rgba(255, 215, 0, ...))
  - Test animations maintain 60 FPS
  - _Requirements: 15.1, 15.2, 15.3, 15.4, 15.5_

- [ ]* 24.1 Write win animation performance tests
  - Test win animations maintain 60 FPS
  - Verify animation loops correctly
  - _Requirements: 15 (Performance Constraint)_

---

### Feature Area 8: Production Deployment

- [ ] 25. Implement Docker configuration
  - Create `Dockerfile` based on Python 3.11-slim
  - Install dependencies from `requirements.txt`
  - Copy application code
  - Expose port 8000
  - Set entrypoint to start FastAPI with uvicorn
  - Create `.dockerignore` file
  - Test Docker image builds successfully
  - _Requirements: 17.1, 17.2, 17.3, 17.4, 17.5_

- [ ] 26. Implement environment configuration
  - Create `.env.example` file with all environment variables
  - Update `backend/main.py` to read environment variables:
    - ENVIRONMENT (development, staging, production)
    - CORS_ORIGINS (allowed origins)
    - RATE_LIMIT_PER_MINUTE (API rate limiting)
    - LOG_LEVEL (debug, info, warning, error)
    - DATABASE_URL (database connection)
    - REDIS_URL (cache connection)
    - SENTRY_DSN (error tracking)
  - Implement environment-specific configuration
  - Add validation for required environment variables
  - _Requirements: 18.1, 18.2, 18.3, 18.4, 18.5, 18.6, 18.7_

- [ ] 27. Implement monitoring and error tracking
  - Install Sentry SDK for frontend and backend
  - Configure Sentry in `frontend/src/main.tsx` with DSN
  - Configure Sentry in `backend/main.py` with DSN
  - Implement error capture for frontend errors
  - Implement error capture for backend errors
  - Add event tracking for game events (game_started, action_taken, session_end)
  - Include metadata with events (timestamps, user context, environment)
  - Set trace sample rate to 10% in production
  - Test error tracking works correctly
  - _Requirements: 19.1, 19.2, 19.3, 19.4, 19.5, 19.6, 19.7_

- [ ] 28. Verify backward compatibility
  - Test Phase 2 games work without Phase 3 features
  - Test Phase 2 API endpoints still function
  - Test Phase 2 game state loads correctly
  - Verify no breaking changes to existing APIs
  - Test Phase 2 clients can interact with Phase 3 backend
  - _Requirements: 20.1, 20.2, 20.3, 20.4, 20.5_

- [ ] 29. Final checkpoint - Production readiness
  - Verify all performance constraints met
  - Verify all tests passing (unit + E2E)
  - Verify test coverage > 80%
  - Verify WCAG AA accessibility compliance
  - Verify responsive design on all screen sizes
  - Verify Docker image builds and runs
  - Verify environment configuration works
  - Verify monitoring and error tracking operational
  - Verify backward compatibility confirmed
  - Ask the user if questions arise

---

## Notes

- Tasks marked with `*` are optional and can be skipped for faster MVP
- Each task references specific requirements for traceability
- Property-based tests validate universal correctness properties
- Unit tests validate specific examples and edge cases
- E2E tests validate complete user workflows
- All performance constraints must be met before deployment
- Accessibility compliance (WCAG AA) must be verified before production
- Backward compatibility with Phase 2 must be maintained

---

## Success Criteria

### Functional Success
- All 8 major features implemented and tested
- All acceptance criteria met
- Zero critical bugs
- All tests passing (unit and E2E)

### Performance Success
- Split < 500ms
- Strategy calculation < 50ms
- Session save < 100ms
- WebSocket message < 200ms
- Page load < 2 seconds
- Animations maintain 60 FPS

### Quality Success
- Test coverage > 80%
- Zero console errors in production
- WCAG AA compliance verified
- Responsive design on all screen sizes

### Deployment Success
- Docker image builds successfully
- Environment configuration works correctly
- Monitoring and error tracking operational
- Backward compatibility confirmed

---

**Status**: ✅ READY FOR IMPLEMENTATION

Begin with Task 1 and proceed sequentially. Each task builds on previous work.
