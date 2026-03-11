# Phase 2.0 Multi-Hand Frontend — Implementation Tasks

**Feature**: Multi-Hand Blackjack (3 Players vs 1 Dealer)  
**Status**: TASKS READY FOR EXECUTION  
**Workflow**: Design-First  
**Created**: March 10, 2026

---

## Task Overview

Total Tasks: 12  
Estimated Time: ~95 minutes  
Complexity: Medium  
Risk: Low

---

## Backend Tasks (15 minutes)

### Task 1: Implement Multi-Hand API Endpoint

**Objective**: Create POST /api/phase2/sessions/{session_id}/multi-hand endpoint

**Subtasks**:
- [ ] 1.1 Create multi_hand.py module
- [ ] 1.2 Define request/response models (Pydantic)
- [ ] 1.3 Implement endpoint logic
- [ ] 1.4 Add input validation
- [ ] 1.5 Add error handling
- [ ] 1.6 Test endpoint with curl

**Acceptance Criteria**:
- Endpoint accepts valid requests
- Endpoint rejects invalid requests (not 3 hands)
- Response includes all required fields
- Error messages are clear
- Tests passing

**Time**: 15 minutes

**Files**:
- `backend/api/multi_hand.py` (new)
- `backend/models.py` (update)
- `backend/main.py` (update)

---

## Frontend Tasks (80 minutes)

### Task 2: Create MultiHandTable Container Component

**Objective**: Build main container component for multi-hand display

**Subtasks**:
- [ ] 2.1 Create MultiHandTable.tsx
- [ ] 2.2 Define component props and state
- [ ] 2.3 Implement render logic
- [ ] 2.4 Add event handlers
- [ ] 2.5 Implement API integration
- [ ] 2.6 Add loading/error states

**Acceptance Criteria**:
- Component renders without errors
- Props properly typed
- State management working
- API integration functional
- Error handling implemented

**Time**: 15 minutes

**Files**:
- `frontend/src/components/MultiHandTable.tsx` (new)
- `frontend/src/types/MultiHand.ts` (new)
- `frontend/src/api/multiHandApi.ts` (new)

---

### Task 3: Create DealerArea Sub-component

**Objective**: Build dealer display component

**Subtasks**:
- [ ] 3.1 Create DealerArea.tsx
- [ ] 3.2 Define component props
- [ ] 3.3 Implement render logic
- [ ] 3.4 Add styling
- [ ] 3.5 Test rendering

**Acceptance Criteria**:
- Component renders dealer upcard
- Hole card hidden initially
- Hole card revealed after resolution
- Styling matches design spec
- Responsive layout

**Time**: 8 minutes

**Files**:
- `frontend/src/components/DealerArea.tsx` (new)
- `frontend/src/styles/DealerArea.css` (new)

---

### Task 4: Create Hand Sub-component

**Objective**: Build reusable hand display component

**Subtasks**:
- [ ] 4.1 Create Hand.tsx
- [ ] 4.2 Define component props
- [ ] 4.3 Implement render logic
- [ ] 4.4 Add card display
- [ ] 4.5 Add total display
- [ ] 4.6 Add styling

**Acceptance Criteria**:
- Component displays hand cards
- Component displays hand total
- Component displays bet amount
- Component displays hand ID
- Styling matches design spec

**Time**: 12 minutes

**Files**:
- `frontend/src/components/Hand.tsx` (new)
- `frontend/src/styles/Hand.css` (new)

---

### Task 5: Create ActionButtons Sub-component

**Objective**: Build action button component

**Subtasks**:
- [ ] 5.1 Create ActionButtons.tsx
- [ ] 5.2 Define component props
- [ ] 5.3 Implement button logic
- [ ] 5.4 Add button availability logic
- [ ] 5.5 Add styling
- [ ] 5.6 Test button interactions

**Acceptance Criteria**:
- Buttons render correctly
- Buttons are context-aware
- Buttons are clickable
- Buttons show loading state
- Buttons are disabled after action
- Styling matches design spec

**Time**: 10 minutes

**Files**:
- `frontend/src/components/ActionButtons.tsx` (new)
- `frontend/src/styles/ActionButtons.css` (new)

---

### Task 6: Create ResultDisplay Sub-component

**Objective**: Build result display component

**Subtasks**:
- [ ] 6.1 Create ResultDisplay.tsx
- [ ] 6.2 Define component props
- [ ] 6.3 Implement render logic
- [ ] 6.4 Add result badge
- [ ] 6.5 Add payout display
- [ ] 6.6 Add advice display
- [ ] 6.7 Add split analysis badge
- [ ] 6.8 Add styling

**Acceptance Criteria**:
- Component displays result badge
- Component displays payout
- Component displays advice
- Component displays split analysis
- Colors match design spec
- All data fields present

**Time**: 12 minutes

**Files**:
- `frontend/src/components/ResultDisplay.tsx` (new)
- `frontend/src/styles/ResultDisplay.css` (new)

---

### Task 7: Create SessionStats Sub-component

**Objective**: Build session statistics display component

**Subtasks**:
- [ ] 7.1 Create SessionStats.tsx
- [ ] 7.2 Define component props
- [ ] 7.3 Implement render logic
- [ ] 7.4 Add KPI calculations
- [ ] 7.5 Add styling

**Acceptance Criteria**:
- Component displays total bet
- Component displays net profit
- Component displays accuracy
- Calculations are correct
- Styling matches design spec

**Time**: 8 minutes

**Files**:
- `frontend/src/components/SessionStats.tsx` (new)
- `frontend/src/styles/SessionStats.css` (new)

---

### Task 8: Implement CSS Styling

**Objective**: Create comprehensive CSS styling

**Subtasks**:
- [ ] 8.1 Create MultiHandTable.css
- [ ] 8.2 Add color scheme
- [ ] 8.3 Add layout styles
- [ ] 8.4 Add responsive styles
- [ ] 8.5 Add animation styles
- [ ] 8.6 Test responsive design

**Acceptance Criteria**:
- Colors match design spec
- Layout matches design spec
- Responsive on 3+ screen sizes
- Animations are smooth
- No layout shifts

**Time**: 10 minutes

**Files**:
- `frontend/src/styles/MultiHandTable.css` (new)
- `frontend/src/styles/variables.css` (update)

---

### Task 9: Implement State Management

**Objective**: Set up component state and hooks

**Subtasks**:
- [ ] 9.1 Create useMultiHand hook
- [ ] 9.2 Implement state initialization
- [ ] 9.3 Implement state transitions
- [ ] 9.4 Implement action handlers
- [ ] 9.5 Test state management

**Acceptance Criteria**:
- State updates correctly
- State persists across renders
- State transitions are valid
- No state mutations
- State is predictable

**Time**: 10 minutes

**Files**:
- `frontend/src/hooks/useMultiHand.ts` (new)

---

### Task 10: Integrate with Backend API

**Objective**: Connect frontend to backend API

**Subtasks**:
- [ ] 10.1 Create API client (multiHandApi.ts)
- [ ] 10.2 Implement API call
- [ ] 10.3 Add error handling
- [ ] 10.4 Add loading states
- [ ] 10.5 Test API integration

**Acceptance Criteria**:
- API calls work correctly
- Error handling implemented
- Loading states visible
- Response data processed correctly
- No race conditions

**Time**: 8 minutes

**Files**:
- `frontend/src/api/multiHandApi.ts` (new)

---

## Testing Tasks (20 minutes)

### Task 11: Write Unit Tests

**Objective**: Create unit tests for components

**Subtasks**:
- [ ] 11.1 Create test files for each component
- [ ] 11.2 Write component rendering tests
- [ ] 11.3 Write prop validation tests
- [ ] 11.4 Write event handler tests
- [ ] 11.5 Run tests and verify coverage

**Acceptance Criteria**:
- All components have tests
- Test coverage > 80%
- All tests passing
- No flaky tests

**Time**: 10 minutes

**Files**:
- `frontend/src/components/__tests__/MultiHandTable.test.tsx` (new)
- `frontend/src/components/__tests__/Hand.test.tsx` (new)
- `frontend/src/components/__tests__/ActionButtons.test.tsx` (new)
- `frontend/src/components/__tests__/ResultDisplay.test.tsx` (new)

---

### Task 12: Write Integration Tests

**Objective**: Create integration tests for full flow

**Subtasks**:
- [ ] 12.1 Create integration test file
- [ ] 12.2 Test full game flow (deal → action → resolve)
- [ ] 12.3 Test error scenarios
- [ ] 12.4 Test API integration
- [ ] 12.5 Run tests and verify

**Acceptance Criteria**:
- Full flow tested
- Error scenarios tested
- API integration tested
- All tests passing
- No flaky tests

**Time**: 10 minutes

**Files**:
- `frontend/src/__tests__/MultiHand.integration.test.tsx` (new)

---

## Deployment Tasks (5 minutes)

### Task 13: Build and Deploy

**Objective**: Build frontend and deploy

**Subtasks**:
- [ ] 13.1 Run npm build
- [ ] 13.2 Verify build output
- [ ] 13.3 Deploy to staging
- [ ] 13.4 Test in staging
- [ ] 13.5 Deploy to production

**Acceptance Criteria**:
- Build succeeds
- No build errors
- Staging deployment works
- Production deployment works
- Feature accessible in production

**Time**: 5 minutes

**Files**:
- None (build process)

---

## Task Dependencies

```
Task 1 (Backend API)
  ↓
Task 2 (MultiHandTable)
  ├→ Task 3 (DealerArea)
  ├→ Task 4 (Hand)
  ├→ Task 5 (ActionButtons)
  ├→ Task 6 (ResultDisplay)
  ├→ Task 7 (SessionStats)
  ├→ Task 8 (CSS Styling)
  ├→ Task 9 (State Management)
  └→ Task 10 (API Integration)
  ↓
Task 11 (Unit Tests)
  ↓
Task 12 (Integration Tests)
  ↓
Task 13 (Build & Deploy)
```

---

## Execution Order

### Phase 1: Backend (15 min)
1. Task 1: Implement API endpoint

### Phase 2: Frontend Components (50 min)
2. Task 2: MultiHandTable container
3. Task 3: DealerArea
4. Task 4: Hand
5. Task 5: ActionButtons
6. Task 6: ResultDisplay
7. Task 7: SessionStats
8. Task 8: CSS Styling
9. Task 9: State Management
10. Task 10: API Integration

### Phase 3: Testing (20 min)
11. Task 11: Unit tests
12. Task 12: Integration tests

### Phase 4: Deployment (5 min)
13. Task 13: Build & Deploy

---

## Success Criteria

### All Tasks Complete

- [x] Backend API implemented
- [x] All components created
- [x] Styling complete
- [x] State management working
- [x] API integration working
- [x] Unit tests passing
- [x] Integration tests passing
- [x] Build successful
- [x] Deployment successful

### Quality Metrics

- Test coverage > 80%
- Zero console errors
- Zero critical bugs
- WCAG AA compliant
- Responsive design verified

### Performance Metrics

- Load time < 2s
- Action response < 500ms
- Smooth animations (60 FPS)
- No memory leaks

---

## Notes

- Tasks can be parallelized (Tasks 3-7 can run in parallel)
- Backend task (Task 1) must complete before frontend testing
- All tests must pass before deployment
- Code review required before merge
- Staging deployment required before production

---

## Rollback Plan

If issues occur:
1. Revert to previous commit
2. Investigate issue
3. Fix and re-test
4. Re-deploy

Rollback time: < 5 minutes

---

**Status**: ✅ TASKS READY FOR EXECUTION

Ready to begin implementation.

**Next Step**: Execute Task 1 (Backend API endpoint)
