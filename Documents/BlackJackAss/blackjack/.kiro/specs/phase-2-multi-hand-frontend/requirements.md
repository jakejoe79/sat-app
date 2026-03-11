# Phase 2.0 Multi-Hand Frontend — Requirements Document

**Feature**: Multi-Hand Blackjack (3 Players vs 1 Dealer)  
**Status**: REQUIREMENTS COMPLETE  
**Workflow**: Design-First  
**Created**: March 10, 2026

---

## Business Requirements

### Feature Goal

Enable users to play 3 simultaneous hands against a single dealer, with integrated strategy advice and split analytics from Phase 2.0 backend.

### User Stories

#### US-1: View Multi-Hand Table

**As a** player  
**I want to** see 3 hands displayed simultaneously with the dealer upcard  
**So that** I can manage multiple hands in a single round

**Acceptance Criteria**:
- [ ] Dealer upcard displayed at top
- [ ] 3 player hands displayed in grid layout
- [ ] Each hand shows cards, total, and bet amount
- [ ] Layout is responsive (desktop/tablet/mobile)
- [ ] Visual hierarchy is clear (dealer prominent)

**Definition of Done**:
- Component renders without errors
- All elements visible and properly positioned
- Responsive design tested on 3+ screen sizes
- No console errors or warnings

---

#### US-2: Execute Hand Actions

**As a** player  
**I want to** click action buttons (Hit/Stand/Split/Double/Surrender) for each hand  
**So that** I can make strategic decisions for each hand independently

**Acceptance Criteria**:
- [ ] Action buttons appear for each hand
- [ ] Buttons are context-aware (only valid actions available)
- [ ] Clicking button sends action to backend
- [ ] UI shows loading state during API call
- [ ] Action is disabled after execution
- [ ] Error message shown if action fails

**Definition of Done**:
- All action buttons functional
- API integration working
- Error handling implemented
- Loading states visible
- No race conditions

---

#### US-3: View Hand Results

**As a** player  
**I want to** see the result (win/loss/push) and payout for each hand  
**So that** I can understand the outcome and learn from my decisions

**Acceptance Criteria**:
- [ ] Result badge displayed (color-coded)
- [ ] Payout amount shown
- [ ] Strategy advice displayed
- [ ] Split EV shown (if split hand)
- [ ] Dealer final hand revealed
- [ ] Session KPIs updated

**Definition of Done**:
- Results display correctly
- Colors match design spec
- All data fields present
- No missing information

---

#### US-4: View Strategy Advice

**As a** player  
**I want to** see recommended action for each hand  
**So that** I can learn basic strategy and improve my play

**Acceptance Criteria**:
- [ ] Advice text displayed for each hand
- [ ] Advice matches Phase 1 strategy table
- [ ] Advice shown before and after action
- [ ] Advice is accurate for hand composition
- [ ] Advice updates if hand changes (e.g., after hit)

**Definition of Done**:
- Strategy advice integrated
- Accuracy verified against strategy table
- Displayed in user-friendly format
- No missing scenarios

---

#### US-5: View Split Analytics

**As a** player  
**I want to** see split EV and profitability for split hands  
**So that** I can understand the value of splitting decisions

**Acceptance Criteria**:
- [ ] Split EV displayed on split hands
- [ ] Profitability shown (profit/loss)
- [ ] Frequency shown (how often split occurs)
- [ ] Badge indicates if split was correct decision
- [ ] Data comes from Phase 2 backend

**Definition of Done**:
- Split analytics integrated
- Data displayed accurately
- Badge styling matches design
- No missing data fields

---

#### US-6: Track Session KPIs

**As a** player  
**I want to** see aggregated statistics (total bet, net profit, accuracy)  
**So that** I can track my overall performance

**Acceptance Criteria**:
- [ ] Total bet amount displayed
- [ ] Net profit calculated and displayed
- [ ] Accuracy percentage shown
- [ ] KPIs updated after each round
- [ ] KPIs persist across multiple rounds

**Definition of Done**:
- KPI calculations correct
- Display updates in real-time
- Persistence working
- No calculation errors

---

## Technical Requirements

### TR-1: Backend API Integration

**Requirement**: Implement POST /api/phase2/sessions/{session_id}/multi-hand endpoint

**Specification**:
- Accept 3 hands with cards and bets
- Accept dealer upcard
- Accept array of actions (one per hand)
- Return dealer final hand
- Return results for each hand
- Return session KPIs

**Acceptance Criteria**:
- [ ] Endpoint accepts valid requests
- [ ] Endpoint rejects invalid requests (not 3 hands)
- [ ] Response includes all required fields
- [ ] Response format matches spec
- [ ] Error messages are clear

**Definition of Done**:
- Endpoint implemented and tested
- Integration tests passing
- Error handling working
- Documentation complete

---

### TR-2: Frontend Component Architecture

**Requirement**: Implement React component hierarchy for multi-hand display

**Specification**:
- MultiHandTable (container)
- DealerArea (sub-component)
- Hand (sub-component, reusable)
- ActionButtons (sub-component)
- ResultDisplay (sub-component)

**Acceptance Criteria**:
- [ ] Components follow React best practices
- [ ] Props are properly typed (TypeScript)
- [ ] State management is clear
- [ ] No prop drilling (use context if needed)
- [ ] Components are testable

**Definition of Done**:
- All components implemented
- TypeScript types defined
- Unit tests passing
- No console warnings

---

### TR-3: Styling and Layout

**Requirement**: Implement CSS styling matching design spec

**Specification**:
- Dark green background (#0d3b1e)
- 3-column grid layout for hands
- Color-coded results (green/red/yellow)
- Responsive design (desktop/tablet/mobile)
- Smooth animations and transitions

**Acceptance Criteria**:
- [ ] Colors match design spec
- [ ] Layout matches design spec
- [ ] Responsive on 3+ screen sizes
- [ ] Animations are smooth
- [ ] No layout shifts

**Definition of Done**:
- CSS implemented
- Design review passed
- Responsive testing passed
- Performance acceptable

---

### TR-4: State Management

**Requirement**: Manage component state for multi-hand game flow

**Specification**:
- Track dealer card
- Track 3 player hands
- Track game phase (deal/action/resolve)
- Track results for each hand
- Track session KPIs

**Acceptance Criteria**:
- [ ] State updates correctly
- [ ] State persists across renders
- [ ] State transitions are valid
- [ ] No state mutations
- [ ] State is predictable

**Definition of Done**:
- State management implemented
- State transitions tested
- No state bugs
- Performance acceptable

---

### TR-5: Error Handling

**Requirement**: Handle errors gracefully

**Specification**:
- Validate input (3 hands required)
- Handle API failures
- Handle network timeouts
- Show user-friendly error messages
- Allow retry on failure

**Acceptance Criteria**:
- [ ] Invalid input rejected
- [ ] API errors handled
- [ ] Network errors handled
- [ ] Error messages clear
- [ ] Retry functionality works

**Definition of Done**:
- Error handling implemented
- Error scenarios tested
- User experience acceptable
- No unhandled exceptions

---

### TR-6: Performance

**Requirement**: Ensure acceptable performance

**Specification**:
- Component load time < 2s
- Action response time < 500ms
- Smooth animations (60 FPS)
- No memory leaks
- Efficient re-renders

**Acceptance Criteria**:
- [ ] Load time < 2s
- [ ] Action response < 500ms
- [ ] Animations smooth
- [ ] No memory leaks
- [ ] React DevTools shows no warnings

**Definition of Done**:
- Performance tested
- Benchmarks met
- No performance issues
- Optimization complete

---

### TR-7: Accessibility

**Requirement**: Ensure WCAG AA compliance

**Specification**:
- Semantic HTML
- ARIA labels
- Keyboard navigation
- Screen reader support
- High contrast colors
- Large touch targets (44px min)

**Acceptance Criteria**:
- [ ] Semantic HTML used
- [ ] ARIA labels present
- [ ] Keyboard navigation works
- [ ] Screen reader compatible
- [ ] Color contrast adequate
- [ ] Touch targets large enough

**Definition of Done**:
- Accessibility audit passed
- WCAG AA compliant
- Keyboard navigation tested
- Screen reader tested

---

### TR-8: Testing

**Requirement**: Comprehensive test coverage

**Specification**:
- Unit tests for components
- Integration tests for API
- E2E tests for full flow
- Error scenario tests
- Performance tests

**Acceptance Criteria**:
- [ ] Unit test coverage > 80%
- [ ] Integration tests passing
- [ ] E2E tests passing
- [ ] Error scenarios tested
- [ ] Performance tests passing

**Definition of Done**:
- All tests passing
- Coverage > 80%
- No flaky tests
- CI/CD integration working

---

## Data Requirements

### DR-1: Hand Data

**Fields**:
- id: number (1-3)
- cards: string[] (e.g., ["A", "7"])
- bet: number (e.g., 10)
- total: number (e.g., 18)
- action: string (e.g., "stand")
- result: string (e.g., "win")
- payout: number (e.g., 15)

**Constraints**:
- Exactly 3 hands per round
- Cards must be valid (2-A)
- Bet must be positive
- Total must be 2-21 (or bust)
- Action must be valid for hand
- Result must be win/loss/push
- Payout must be non-negative

---

### DR-2: Dealer Data

**Fields**:
- upcard: string (e.g., "10")
- hole_card: string (e.g., "6")
- final_hand: string[] (e.g., ["10", "6", "K"])
- total: number (e.g., 16)
- busted: boolean

**Constraints**:
- Upcard must be valid (2-A)
- Hole card must be valid (2-A)
- Final hand must be valid
- Total must be 2-21 (or bust)
- Busted must match total > 21

---

### DR-3: Session KPI Data

**Fields**:
- total_bet: number (sum of all bets)
- total_payout: number (sum of all payouts)
- net_profit: number (total_payout - total_bet)
- correct_decisions: number (count of correct actions)
- accuracy: number (percentage 0-100)

**Constraints**:
- All values must be non-negative
- Accuracy must be 0-100
- Correct decisions must be <= 3

---

## Integration Requirements

### IR-1: Phase 1 Integration

**Requirement**: Use Phase 1 strategy advice

**Specification**:
- Call Phase 1 strategy table for advice
- Display advice for each hand
- Verify advice accuracy

**Acceptance Criteria**:
- [ ] Strategy advice integrated
- [ ] Advice matches strategy table
- [ ] Advice displayed correctly

---

### IR-2: Phase 2 Integration

**Requirement**: Use Phase 2 split analytics

**Specification**:
- Display split EV for split hands
- Display split profitability
- Display split frequency

**Acceptance Criteria**:
- [ ] Split analytics integrated
- [ ] Data displayed correctly
- [ ] Calculations accurate

---

### IR-3: Session Management

**Requirement**: Integrate with existing session management

**Specification**:
- Use existing session ID
- Persist results to session
- Update session KPIs

**Acceptance Criteria**:
- [ ] Session integration working
- [ ] Results persisted
- [ ] KPIs updated

---

## Non-Functional Requirements

### NFR-1: Usability

- Intuitive UI (no training required)
- Clear visual hierarchy
- Responsive design
- Fast feedback (< 500ms)

### NFR-2: Reliability

- 99.9% uptime
- Zero data loss
- Graceful error handling
- Automatic recovery

### NFR-3: Performance

- Load time < 2s
- Action response < 500ms
- Smooth animations (60 FPS)
- Memory usage < 100MB

### NFR-4: Security

- Input validation
- XSS prevention
- CSRF protection
- Secure API calls

### NFR-5: Maintainability

- Clean code
- Well-documented
- Testable
- Extensible

---

## Constraints

### C-1: Browser Support

- Chrome 90+
- Firefox 88+
- Safari 14+
- Edge 90+

### C-2: Dependencies

- React 18+
- TypeScript 4.5+
- Axios (existing)
- No new major dependencies

### C-3: Timeline

- Design: Complete ✅
- Requirements: Complete ✅
- Implementation: ~50 minutes
- Testing: ~30 minutes
- Deployment: ~15 minutes

### C-4: Resources

- 1 Frontend Developer
- 1 Backend Developer (for API)
- 1 QA Engineer

---

## Acceptance Criteria Summary

### Must Have (MVP)

- [x] Display 3 hands vs dealer
- [x] Execute actions per hand
- [x] Show results and payouts
- [x] Display strategy advice
- [x] Track session KPIs

### Should Have

- [x] Show split analytics
- [x] Responsive design
- [x] Error handling
- [x] Accessibility

### Nice to Have

- [ ] Hand history
- [ ] Statistics dashboard
- [ ] Multiplayer mode
- [ ] Achievements

---

## Success Metrics

### Functional Success

- All user stories completed
- All acceptance criteria met
- All tests passing
- Zero critical bugs

### Performance Success

- Load time < 2s
- Action response < 500ms
- Smooth animations
- No memory leaks

### Quality Success

- Test coverage > 80%
- WCAG AA compliant
- Zero console errors
- Code review approved

---

## Glossary

- **Hand**: A set of cards for one player
- **Upcard**: Dealer's visible card
- **Hole card**: Dealer's hidden card
- **Action**: Player decision (Hit/Stand/Split/etc)
- **Payout**: Amount won/lost on a hand
- **KPI**: Key Performance Indicator
- **EV**: Expected Value
- **Accuracy**: Percentage of correct decisions

---

## References

- Design Document: `design.md`
- Phase 1 Strategy: `backend/strategy.py`
- Phase 2 Simulator: `backend/simulator_phase2.py`
- API Spec: `BACKEND_SPEC.md`

---

**Status**: ✅ REQUIREMENTS COMPLETE

Ready for task creation and implementation.
