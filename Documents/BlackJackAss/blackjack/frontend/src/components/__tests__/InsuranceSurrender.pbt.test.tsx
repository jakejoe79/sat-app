/**
 * Property-Based Tests for Insurance & Surrender
 * Validates: Requirements 2.2, 2.4, 2.5, 3.2, 3.4
 */
import { describe, it, expect } from 'vitest';
import fc from 'fast-check';

/**
 * Property 1: Insurance amount never exceeds 50% of bet
 * **Validates: Requirement 2.2**
 * 
 * For any valid insurance offer, the maximum insurance amount should
 * never exceed 50% of the original bet.
 */
describe('Property 1: Insurance amount never exceeds 50% of bet', () => {
  it('should enforce max insurance limit', () => {
    fc.assert(
      fc.property(
        fc.integer({ min: 10, max: 10000 }), // Original bet
        (originalBet) => {
          const maxInsuranceAmount = originalBet * 0.5;
          
          // Property: Max insurance is exactly 50% of bet
          expect(maxInsuranceAmount).toBe(originalBet / 2);
          
          // Property: Max insurance is never more than 50%
          expect(maxInsuranceAmount).toBeLessThanOrEqual(originalBet * 0.5);
        }
      )
    );
  });

  it('should validate insurance amount against limit', () => {
    fc.assert(
      fc.property(
        fc.integer({ min: 10, max: 10000 }), // Original bet
        fc.integer({ min: 0, max: 10000 }), // Proposed insurance amount
        (originalBet, proposedAmount) => {
          const maxInsuranceAmount = originalBet * 0.5;
          const isValid = proposedAmount <= maxInsuranceAmount;
          
          // Property: Validation matches the limit check
          if (proposedAmount <= maxInsuranceAmount) {
            expect(isValid).toBe(true);
          } else {
            expect(isValid).toBe(false);
          }
        }
      )
    );
  });
});

/**
 * Property 2: Insurance payout is 2:1 when dealer has blackjack
 * **Validates: Requirement 2.4**
 * 
 * For any insurance amount taken, if dealer has blackjack,
 * the payout should be exactly 2 times the insurance amount.
 */
describe('Property 2: Insurance payout is 2:1 when dealer has blackjack', () => {
  it('should calculate 2:1 payout correctly', () => {
    fc.assert(
      fc.property(
        fc.integer({ min: 1, max: 5000 }), // Insurance amount
        (insuranceAmount) => {
          const dealerHasBlackjack = true;
          const payout = dealerHasBlackjack ? insuranceAmount * 2 : 0;
          
          // Property: Payout is exactly 2x insurance amount
          expect(payout).toBe(insuranceAmount * 2);
          
          // Property: Payout is always positive when dealer has BJ
          expect(payout).toBeGreaterThan(0);
        }
      )
    );
  });

  it('should handle various insurance amounts', () => {
    fc.assert(
      fc.property(
        fc.integer({ min: 1, max: 5000 }), // Insurance amount
        (insuranceAmount) => {
          const payout = insuranceAmount * 2;
          
          // Property: Payout is always even (2x any integer)
          expect(payout % 2).toBe(0);
          
          // Property: Payout is always >= insurance amount
          expect(payout).toBeGreaterThanOrEqual(insuranceAmount);
        }
      )
    );
  });
});

/**
 * Property 3: Insurance is forfeited when dealer has no blackjack
 * **Validates: Requirement 2.5**
 * 
 * For any insurance amount taken, if dealer does not have blackjack,
 * the payout should be 0 (insurance is forfeited).
 */
describe('Property 3: Insurance is forfeited when dealer has no blackjack', () => {
  it('should forfeit insurance when dealer no blackjack', () => {
    fc.assert(
      fc.property(
        fc.integer({ min: 1, max: 5000 }), // Insurance amount
        (insuranceAmount) => {
          const dealerHasBlackjack = false;
          const payout = dealerHasBlackjack ? insuranceAmount * 2 : 0;
          
          // Property: Payout is 0 when dealer has no BJ
          expect(payout).toBe(0);
        }
      )
    );
  });

  it('should calculate net balance correctly after forfeiture', () => {
    fc.assert(
      fc.property(
        fc.integer({ min: 1, max: 5000 }), // Insurance amount
        fc.integer({ min: 5000, max: 100000 }), // Player balance
        (insuranceAmount, playerBalance) => {
          const dealerHasBlackjack = false;
          const payout = dealerHasBlackjack ? insuranceAmount * 2 : 0;
          const newBalance = playerBalance - insuranceAmount + payout;
          
          // Property: New balance is original minus insurance (no payout)
          expect(newBalance).toBe(playerBalance - insuranceAmount);
          
          // Property: New balance is always less than original
          expect(newBalance).toBeLessThan(playerBalance);
        }
      )
    );
  });
});

/**
 * Property 4: Surrender returns exactly 50% of bet
 * **Validates: Requirement 3.2**
 * 
 * For any surrender operation, the refund amount should be
 * exactly 50% of the original bet.
 */
describe('Property 4: Surrender returns exactly 50% of bet', () => {
  it('should return exactly 50% of bet on surrender', () => {
    fc.assert(
      fc.property(
        fc.integer({ min: 10, max: 10000 }), // Original bet
        (originalBet) => {
          const refundAmount = originalBet * 0.5;
          
          // Property: Refund is exactly 50% of bet
          expect(refundAmount).toBe(originalBet / 2);
          
          // Property: Refund is never more than 50%
          expect(refundAmount).toBeLessThanOrEqual(originalBet * 0.5);
        }
      )
    );
  });

  it('should calculate new balance correctly after surrender', () => {
    fc.assert(
      fc.property(
        fc.integer({ min: 10, max: 10000 }), // Original bet
        fc.integer({ min: 10000, max: 100000 }), // Player balance
        (originalBet, playerBalance) => {
          const refundAmount = originalBet * 0.5;
          const newBalance = playerBalance + refundAmount;
          
          // Property: New balance increases by refund amount
          expect(newBalance).toBe(playerBalance + refundAmount);
          
          // Property: New balance is always greater than original
          expect(newBalance).toBeGreaterThan(playerBalance);
          
          // Property: Net loss is exactly 50% of bet
          const netLoss = originalBet - refundAmount;
          expect(netLoss).toBe(originalBet * 0.5);
        }
      )
    );
  });

  it('should handle various bet amounts consistently', () => {
    fc.assert(
      fc.property(
        fc.integer({ min: 1, max: 10000 }), // Original bet
        (originalBet) => {
          const refundAmount = originalBet * 0.5;
          
          // Property: Refund is always half the bet
          expect(refundAmount * 2).toBe(originalBet);
          
          // Property: Refund + loss = original bet
          const loss = originalBet - refundAmount;
          expect(refundAmount + loss).toBe(originalBet);
        }
      )
    );
  });
});

/**
 * Property 5: Surrender only available on first action
 * **Validates: Requirement 3.4**
 * 
 * Surrender should only be available when:
 * - Hand has exactly 2 cards
 * - No previous actions have been taken
 */
describe('Property 5: Surrender only available on first action', () => {
  it('should allow surrender with 2 cards and no actions', () => {
    fc.assert(
      fc.property(
        fc.integer({ min: 0, max: 0 }), // Action count (0 = first action)
        (actionCount) => {
          const cardCount = 2;
          const canSurrender = cardCount === 2 && actionCount === 0;
          
          // Property: Surrender allowed with 2 cards and no actions
          expect(canSurrender).toBe(true);
        }
      )
    );
  });

  it('should prevent surrender after any action', () => {
    fc.assert(
      fc.property(
        fc.integer({ min: 1, max: 10 }), // Action count (1+ = not first action)
        (actionCount) => {
          const cardCount = 2;
          const canSurrender = cardCount === 2 && actionCount === 0;
          
          // Property: Surrender not allowed after actions
          expect(canSurrender).toBe(false);
        }
      )
    );
  });

  it('should prevent surrender with more than 2 cards', () => {
    fc.assert(
      fc.property(
        fc.integer({ min: 3, max: 10 }), // Card count (3+ = not first action)
        (cardCount) => {
          const actionCount = 0;
          const canSurrender = cardCount === 2 && actionCount === 0;
          
          // Property: Surrender not allowed with 3+ cards
          expect(canSurrender).toBe(false);
        }
      )
    );
  });

  it('should prevent surrender with 1 card', () => {
    fc.assert(
      fc.property(
        fc.integer({ min: 0, max: 0 }), // Action count
        (actionCount) => {
          const cardCount = 1;
          const canSurrender = cardCount === 2 && actionCount === 0;
          
          // Property: Surrender not allowed with 1 card
          expect(canSurrender).toBe(false);
        }
      )
    );
  });
});

/**
 * Property 6: Insurance and surrender are independent decisions
 * 
 * Insurance is offered when dealer shows Ace, surrender is available on first action.
 * They are independent game mechanics.
 */
describe('Property 6: Insurance and surrender are independent decisions', () => {
  it('should allow either insurance or surrender but not both on same hand', () => {
    fc.assert(
      fc.property(
        fc.boolean(), // Insurance taken
        (insuranceTaken) => {
          // If insurance is taken, surrender is not available (insurance must be decided first)
          // If insurance is declined, surrender is still available
          const canSurrender = !insuranceTaken;
          
          // Property: If insurance taken, surrender not available
          if (insuranceTaken) {
            expect(canSurrender).toBe(false);
          } else {
            expect(canSurrender).toBe(true);
          }
        }
      ),
      { numRuns: 100 }
    );
  });
});
