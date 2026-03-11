# Phase 3: Advanced Features — Requirements Document

**Feature**: Phase 3 Advanced Features  
**Status**: REQUIREMENTS APPROVED  
**Workflow**: Design-First  
**Created**: March 11, 2026

---

## Introduction

Phase 3 introduces sophisticated gameplay features that significantly enhance user experience and engagement. This requirements document formalizes the technical and functional requirements derived from the approved design document. The phase encompasses 8 major features: Split Hands, Insurance & Surrender, Session Persistence, Strategy Engine, Multiplayer Foundation, Testing Suite, Animation Polish, and Production Deployment.

All requirements maintain backward compatibility with Phase 2 while introducing new state management patterns (Zustand with persistence), WebSocket architecture for multiplayer, and advanced strategy calculations (Hi-Lo counting, Kelly Criterion).

---

## Glossary

- **System**: The Phase 3 Blackjack application (frontend + backend)
- **Player**: A user interacting with the game
- **Hand**: A set of cards dealt to a player in a single game round
- **Pair**: Two cards of equal rank
- **Ace Split**: A split of two Aces (special case with restrictions)
- **Resplit**: Splitting a hand that was already split
- **Insurance**: Optional side bet when dealer shows Ace
- **Surrender**: Optional action to forfeit a hand and recover 50% of bet
- **Session**: A continuous game state persisted across page reloads
- **Checksum**: SHA-256 hash used to validate session integrity
- **True Count**: Running count adjusted for decks remaining (Hi-Lo strategy)
- **Kelly Criterion**: Mathematical formula for optimal bet sizing
- **WebSocket**: Bidirectional communication protocol for multiplayer
- **Room**: A multiplayer game space where multiple players play together
- **Zustand Store**: Client-side state management library with persistence
- **LocalStorage**: Browser API for persisting data across sessions
- **WCAG AA**: Web Content Accessibility Guidelines Level AA compliance

---

## Requirements

### Requirement 1: Split Hands Functionality

**User Story**: As a player, I want to split pairs into separate hands, so that I can play multiple hands simultaneously and increase my winning opportunities.

#### Acceptance Criteria

1. WHEN a player has a pair (two cards of equal rank) THEN THE System SHALL display a "Split" button as an available action
2. WHEN a player clicks the Split button THEN THE System SHALL divide the pair into two separate hands, each receiving a new card from the deck
3. WHEN a player splits Aces THEN THE System SHALL restrict each Ace to receive only one additional card and prevent resplitting
4. WHEN a player splits non-Ace pairs THEN THE System SHALL allow resplitting up to 3 times (maximum 4 hands total)
5. WHEN a player splits a hand THEN THE System SHALL automatically deduct an amount equal to the original bet from the player's balance for the new hand
6. WHEN a player has multiple hands after splitting THEN THE System SHALL require the player to play each hand sequentially, starting with the leftmost hand
7. WHEN a player completes play on one hand THEN THE System SHALL automatically advance to the next unplayed hand
8. WHEN a player has completed all split hands THEN THE System SHALL proceed to the dealer's turn

#### Performance Constraint

- Split operation SHALL complete within 500ms

---

### Requirement 2: Insurance Option

**User Story**: As a player, I want to take insurance when the dealer shows an Ace, so that I can protect my bet against dealer blackjack.

#### Acceptance Criteria

1. WHEN the dealer's upcard is an Ace THEN THE System SHALL offer an insurance option to the player
2. WHEN insurance is offered THEN THE System SHALL display the maximum insurance amount (50% of the original bet)
3. WHEN a player accepts insurance THEN THE System SHALL deduct the insurance amount from the player's balance
4. WHEN the dealer has blackjack and the player took insurance THEN THE System SHALL pay the insurance bet at 2:1 odds
5. WHEN the dealer does not have blackjack and the player took insurance THEN THE System SHALL forfeit the insurance bet
6. WHEN a player declines insurance THEN THE System SHALL proceed with normal play
7. WHEN insurance is offered THEN THE System SHALL require the player to decide before any other actions are taken

---

### Requirement 3: Surrender Option

**User Story**: As a player, I want to surrender my hand on the first action, so that I can minimize losses in unfavorable situations.

#### Acceptance Criteria

1. WHEN a player has exactly 2 cards and has not taken any other action THEN THE System SHALL display a "Surrender" button
2. WHEN a player clicks Surrender THEN THE System SHALL immediately end that hand and return 50% of the original bet to the player
3. WHEN a player surrenders THEN THE System SHALL mark the hand as surrendered and remove it from active play
4. WHEN a player has taken any action other than surrender (hit, stand, split, double, insurance) THEN THE System SHALL disable the Surrender button
5. WHEN a player surrenders THEN THE System SHALL proceed to the next hand or dealer's turn as appropriate

---

### Requirement 4: Session Persistence

**User Story**: As a player, I want my game state to persist across page reloads, so that I can resume my game without losing progress.

#### Acceptance Criteria

1. WHEN a player takes any action during gameplay THEN THE System SHALL automatically save the current game state to LocalStorage within 100ms
2. WHEN a player reloads the page during an active game THEN THE System SHALL restore the previous game state from LocalStorage
3. WHEN the System restores a session THEN THE System SHALL validate the session checksum before loading
4. WHEN a session checksum is invalid THEN THE System SHALL discard the corrupted session and start a new game
5. WHEN a session is older than 24 hours THEN THE System SHALL discard the expired session and start a new game
6. WHEN a player's balance is outside the valid range (0 to 1,000,000) THEN THE System SHALL discard the invalid session and start a new game
7. WHEN a player completes a game THEN THE System SHALL clear the persisted session from LocalStorage
8. WHEN a player explicitly starts a new game THEN THE System SHALL clear the persisted session from LocalStorage

#### Performance Constraint

- Session save operation SHALL complete within 100ms

#### Saved State Elements

- Session ID (UUID)
- Player balance
- Current hands (cards, bets, status)
- Dealer cards
- Game phase (betting, playerTurn, dealerTurn, complete)
- Timestamp
- Checksum (SHA-256)

---

### Requirement 5: Strategy Engine - Basic Strategy

**User Story**: As a player, I want to receive strategy recommendations based on basic blackjack strategy, so that I can make optimal decisions.

#### Acceptance Criteria

1. WHEN a player is deciding on an action THEN THE System SHALL display a strategy recommendation based on the player's hand total and the dealer's upcard
2. WHEN the System provides a recommendation THEN THE System SHALL indicate the recommended action (hit, stand, split, double, surrender, or insurance)
3. WHEN the System provides a recommendation THEN THE System SHALL display a confidence level (0-1 scale)
4. WHEN the System provides a recommendation THEN THE System SHALL display the expected value of the recommended action
5. WHEN a player's hand is soft (contains an Ace counted as 11) THEN THE System SHALL use soft hand strategy tables
6. WHEN a player's hand is hard (no Ace or Ace counted as 1) THEN THE System SHALL use hard hand strategy tables
7. WHEN a player has a pair THEN THE System SHALL use pair splitting strategy tables

#### Performance Constraint

- Strategy calculation SHALL complete within 50ms

---

### Requirement 6: Strategy Engine - Hi-Lo Card Counting

**User Story**: As a player, I want the system to track card count using Hi-Lo strategy, so that I can adjust my betting based on deck composition.

#### Acceptance Criteria

1. WHEN a card is dealt THEN THE System SHALL update the running count (increment for 2-6, decrement for 10-A, no change for 7-9)
2. WHEN the running count is updated THEN THE System SHALL calculate the true count by dividing by estimated decks remaining
3. WHEN a new shoe is started THEN THE System SHALL reset the running count to zero
4. WHEN the true count is positive THEN THE System SHALL indicate a player advantage
5. WHEN the true count is negative THEN THE System SHALL indicate a dealer advantage
6. WHEN the true count changes THEN THE System SHALL update the betting recommendation in real-time

---

### Requirement 7: Strategy Engine - Kelly Criterion Betting

**User Story**: As a player, I want the system to recommend optimal bet sizes using Kelly Criterion, so that I can maximize long-term bankroll growth.

#### Acceptance Criteria

1. WHEN the System calculates a betting recommendation THEN THE System SHALL use the Kelly Criterion formula: f = (bp - q) / b
2. WHEN calculating Kelly Criterion THEN THE System SHALL use the true count to estimate win probability (true count +1 ≈ 0.5% player advantage)
3. WHEN calculating Kelly Criterion THEN THE System SHALL ensure the recommended bet is at least the base unit
4. WHEN calculating Kelly Criterion THEN THE System SHALL ensure the recommended bet does not exceed the player's current balance
5. WHEN the System provides a betting recommendation THEN THE System SHALL display the base unit, recommended bet, true count, and win probability

---

### Requirement 8: Multiplayer Foundation - Room Management

**User Story**: As a player, I want to join multiplayer rooms and play with other players, so that I can enjoy a social gaming experience.

#### Acceptance Criteria

1. WHEN a player navigates to the multiplayer lobby THEN THE System SHALL display a list of available game rooms
2. WHEN a player creates a new room THEN THE System SHALL generate a unique room ID and add the player as the room creator
3. WHEN a player joins an existing room THEN THE System SHALL add the player to that room and broadcast a player_joined message to all players
4. WHEN a player joins a room THEN THE System SHALL receive the current game state from the server
5. WHEN a player leaves a room THEN THE System SHALL broadcast a player_left message to all remaining players
6. WHEN a room becomes empty THEN THE System SHALL delete the room from the server

---

### Requirement 9: Multiplayer Foundation - Turn Synchronization

**User Story**: As a player in a multiplayer game, I want my actions to be synchronized with other players, so that the game state remains consistent.

#### Acceptance Criteria

1. WHEN a player takes an action THEN THE System SHALL send the action to the server via WebSocket
2. WHEN the server receives an action THEN THE System SHALL validate the action and update the game state
3. WHEN the game state is updated THEN THE System SHALL broadcast the updated state to all players in the room
4. WHEN a player receives a game state update THEN THE System SHALL update the local game state and re-render the UI
5. WHEN multiple players are in a room THEN THE System SHALL enforce turn order (only one player can act at a time)
6. WHEN a player's turn is complete THEN THE System SHALL automatically advance to the next player's turn

---

### Requirement 10: Multiplayer Foundation - Reconnection Handling

**User Story**: As a player in a multiplayer game, I want the system to handle connection drops gracefully, so that I can resume playing without losing my game state.

#### Acceptance Criteria

1. WHEN a WebSocket connection is lost THEN THE System SHALL attempt to reconnect using exponential backoff (1s, 2s, 4s, 8s, 16s)
2. WHEN the System attempts to reconnect THEN THE System SHALL make a maximum of 5 reconnection attempts
3. WHEN a reconnection is successful THEN THE System SHALL reset the reconnection attempt counter
4. WHEN a player reconnects THEN THE System SHALL request the full game state from the server
5. WHEN a player reconnects THEN THE System SHALL replay any missed actions from the action queue
6. WHEN all reconnection attempts fail THEN THE System SHALL display an error message and offer to start a new game
7. WHEN a WebSocket connection is lost THEN THE System SHALL display a visual indicator (e.g., "Reconnecting...") to the player

---

### Requirement 11: Testing - Unit Tests

**User Story**: As a developer, I want comprehensive unit tests for all features, so that I can ensure code quality and catch regressions.

#### Acceptance Criteria

1. WHEN the test suite runs THEN THE System SHALL execute unit tests for split hands functionality
2. WHEN the test suite runs THEN THE System SHALL execute unit tests for insurance logic
3. WHEN the test suite runs THEN THE System SHALL execute unit tests for surrender logic
4. WHEN the test suite runs THEN THE System SHALL execute unit tests for session persistence
5. WHEN the test suite runs THEN THE System SHALL execute unit tests for Hi-Lo card counting
6. WHEN the test suite runs THEN THE System SHALL execute unit tests for Kelly Criterion calculations
7. WHEN the test suite runs THEN THE System SHALL execute unit tests for WebSocket message handling
8. WHEN all unit tests pass THEN THE System SHALL report 100% test success rate

#### Coverage Requirement

- Test coverage SHALL exceed 80% of codebase

---

### Requirement 12: Testing - End-to-End Tests

**User Story**: As a developer, I want end-to-end tests that verify complete user workflows, so that I can ensure features work correctly in realistic scenarios.

#### Acceptance Criteria

1. WHEN the E2E test suite runs THEN THE System SHALL execute a complete split hands workflow test
2. WHEN the E2E test suite runs THEN THE System SHALL execute a complete insurance workflow test
3. WHEN the E2E test suite runs THEN THE System SHALL execute a complete surrender workflow test
4. WHEN the E2E test suite runs THEN THE System SHALL execute a session persistence workflow test (reload during game)
5. WHEN the E2E test suite runs THEN THE System SHALL execute a multiplayer room creation and join workflow test
6. WHEN the E2E test suite runs THEN THE System SHALL execute a multiplayer turn synchronization workflow test
7. WHEN all E2E tests pass THEN THE System SHALL report 100% test success rate

---

### Requirement 13: Animation Polish - Card Dealing

**User Story**: As a player, I want smooth card dealing animations, so that the game feels polished and engaging.

#### Acceptance Criteria

1. WHEN a card is dealt THEN THE System SHALL animate the card from the deck to its destination
2. WHEN a card is animated THEN THE System SHALL use a 3D rotation effect (rotateY from 180deg to 0deg)
3. WHEN a card is animated THEN THE System SHALL use a smooth easing function (cubic-bezier)
4. WHEN a card is animated THEN THE System SHALL complete the animation within 600ms
5. WHEN multiple cards are dealt THEN THE System SHALL stagger the animations with appropriate delays

#### Performance Constraint

- Card animations SHALL maintain 60 FPS

---

### Requirement 14: Animation Polish - Split Animation

**User Story**: As a player, I want smooth split animations, so that the split action is visually clear.

#### Acceptance Criteria

1. WHEN a player splits a hand THEN THE System SHALL animate the hand splitting into two separate hands
2. WHEN a hand is split THEN THE System SHALL translate the hands horizontally to their final positions
3. WHEN a hand is split THEN THE System SHALL complete the animation within 500ms
4. WHEN a hand is split THEN THE System SHALL use a smooth easing function (ease-out)

#### Performance Constraint

- Split animations SHALL maintain 60 FPS

---

### Requirement 15: Animation Polish - Win Celebration

**User Story**: As a player, I want celebratory animations when I win, so that the game provides positive feedback.

#### Acceptance Criteria

1. WHEN a player wins a hand THEN THE System SHALL display a win celebration animation
2. WHEN a win is celebrated THEN THE System SHALL use a pulsing glow effect (box-shadow animation)
3. WHEN a win is celebrated THEN THE System SHALL use gold/yellow colors (rgba(255, 215, 0, ...))
4. WHEN a win is celebrated THEN THE System SHALL loop the animation for 1 second
5. WHEN a win is celebrated THEN THE System SHALL display a "WIN" message overlay

#### Performance Constraint

- Win animations SHALL maintain 60 FPS

---

### Requirement 16: Accessibility Compliance

**User Story**: As a player with accessibility needs, I want the system to be fully accessible, so that I can play the game using assistive technologies.

#### Acceptance Criteria

1. WHEN the System is evaluated THEN THE System SHALL comply with WCAG AA accessibility standards
2. WHEN a player uses keyboard navigation THEN THE System SHALL support all game actions via keyboard
3. WHEN a player uses a screen reader THEN THE System SHALL provide appropriate ARIA labels for all interactive elements
4. WHEN the System displays colors THEN THE System SHALL maintain a contrast ratio of at least 4.5:1 for text
5. WHEN the System displays interactive elements THEN THE System SHALL ensure minimum touch target size of 44px × 44px
6. WHEN a player focuses on an interactive element THEN THE System SHALL display a visible focus indicator
7. WHEN the System displays animations THEN THE System SHALL respect the prefers-reduced-motion media query

---

### Requirement 17: Production Deployment - Docker Configuration

**User Story**: As a DevOps engineer, I want the system to be containerized, so that I can deploy it consistently across environments.

#### Acceptance Criteria

1. WHEN the System is built THEN THE System SHALL create a Docker image based on Python 3.11-slim
2. WHEN the Docker image is built THEN THE System SHALL install all dependencies from requirements.txt
3. WHEN the Docker container runs THEN THE System SHALL expose port 8000
4. WHEN the Docker container runs THEN THE System SHALL start the FastAPI server with uvicorn
5. WHEN the Docker container runs THEN THE System SHALL accept environment variables for configuration

---

### Requirement 18: Production Deployment - Environment Configuration

**User Story**: As a DevOps engineer, I want to configure the system via environment variables, so that I can manage different deployment environments.

#### Acceptance Criteria

1. WHEN the System starts THEN THE System SHALL read the ENVIRONMENT variable (development, staging, production)
2. WHEN the System starts THEN THE System SHALL read the CORS_ORIGINS variable for allowed origins
3. WHEN the System starts THEN THE System SHALL read the RATE_LIMIT_PER_MINUTE variable for API rate limiting
4. WHEN the System starts THEN THE System SHALL read the LOG_LEVEL variable (debug, info, warning, error)
5. WHEN the System starts THEN THE System SHALL read the DATABASE_URL variable for database connection
6. WHEN the System starts THEN THE System SHALL read the REDIS_URL variable for cache connection
7. WHEN the System starts THEN THE System SHALL read the SENTRY_DSN variable for error tracking

---

### Requirement 19: Production Deployment - Monitoring and Error Tracking

**User Story**: As a DevOps engineer, I want comprehensive monitoring and error tracking, so that I can quickly identify and resolve production issues.

#### Acceptance Criteria

1. WHEN an error occurs in the frontend THEN THE System SHALL capture the error and send it to Sentry
2. WHEN an error is captured THEN THE System SHALL include the error message, stack trace, and context
3. WHEN an error is captured THEN THE System SHALL include the environment (development, staging, production)
4. WHEN a game event occurs THEN THE System SHALL track the event with relevant metadata (e.g., game_started, action_taken, session_end)
5. WHEN events are tracked THEN THE System SHALL include timestamps and user context
6. WHEN the System is running THEN THE System SHALL log all significant events to the console/file
7. WHEN the System is running in production THEN THE System SHALL set the trace sample rate to 10% to avoid excessive logging

---

### Requirement 20: Backward Compatibility

**User Story**: As a user, I want Phase 3 features to not affect Phase 2 functionality, so that existing games continue to work correctly.

#### Acceptance Criteria

1. WHEN a player plays a game without using Phase 3 features THEN THE System SHALL behave identically to Phase 2
2. WHEN a player uses Phase 2 features (multi-hand, basic strategy) THEN THE System SHALL continue to function correctly
3. WHEN the System loads a Phase 2 game state THEN THE System SHALL be fully compatible with Phase 3
4. WHEN the System saves a game state THEN THE System SHALL maintain backward compatibility with Phase 2 clients
5. WHEN the System processes Phase 2 API requests THEN THE System SHALL handle them correctly without modification

---

### Requirement 21: Performance Constraints

**User Story**: As a player, I want the system to be responsive and fast, so that I have a smooth gaming experience.

#### Acceptance Criteria

1. WHEN a player clicks Split THEN THE System SHALL complete the split operation within 500ms
2. WHEN the Strategy Engine calculates a recommendation THEN THE System SHALL complete within 50ms
3. WHEN a player takes an action THEN THE System SHALL save the session within 100ms
4. WHEN a WebSocket message is sent THEN THE System SHALL deliver it within 200ms
5. WHEN the page loads THEN THE System SHALL complete initial load within 2 seconds
6. WHEN animations play THEN THE System SHALL maintain 60 frames per second
7. WHEN the System processes multiple concurrent games THEN THE System SHALL maintain all performance constraints

---

### Requirement 22: Scalability

**User Story**: As a system administrator, I want the system to handle multiple concurrent games, so that many players can play simultaneously.

#### Acceptance Criteria

1. WHEN multiple players join multiplayer rooms THEN THE System SHALL handle concurrent WebSocket connections
2. WHEN the System processes multiple game states THEN THE System SHALL maintain data consistency
3. WHEN the System scales THEN THE System SHALL use Redis for caching and session management
4. WHEN the System scales THEN THE System SHALL support horizontal scaling (multiple backend instances)
5. WHEN the System scales THEN THE System SHALL distribute WebSocket connections across multiple servers

---

## Out of Scope

The following items are explicitly out of scope for Phase 3:

- Advanced resplit (splitDepth > 2)
- Real-time collaboration (simultaneous hand editing)
- User authentication and accounts
- Leaderboards and rankings
- Advanced analytics and reporting
- Mobile app (web-only for Phase 3)
- Voice chat or video features
- Blockchain/cryptocurrency integration
- AI opponent players

---

## Success Criteria

### Functional Success
- All 8 major features implemented and tested
- All acceptance criteria met
- Zero critical bugs
- All tests passing (unit and E2E)

### Performance Success
- All performance constraints met (split < 500ms, strategy < 50ms, save < 100ms, WebSocket < 200ms)
- No memory leaks detected
- Animations maintain 60 FPS
- Page load < 2 seconds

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

## Document History

| Version | Date | Author | Status |
|---------|------|--------|--------|
| 1.0 | 2026-03-11 | Design Team | APPROVED |

