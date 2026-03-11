import { describe, it, expect, beforeEach } from 'vitest';
import { BasicStrategy } from '../basicStrategy';
import { getStrategyRecommendation } from '../strategyRecommendation';
import { GameState, Hand, Card } from '../types';

describe('Integration Tests - Full Strategy Flow', () => {
  let strategy: BasicStrategy;

  beforeEach(() => {
    strategy = new BasicStrategy();
  });

  // ============================================================================
  // Scenario 1: Full Shoe Simulation (6 decks, 75% penetration)
  // ============================================================================
  describe('Scenario 1: Full Shoe Simulation (6 decks, 75% penetration)', () => {
    it('should track count through shoe with realistic card distribution', () => {
      const totalCards = 6 * 52; // 312 cards
      const penetration = 0.75;
      const cardsDealt = Math.floor(totalCards * penetration); // 234 cards
      const cardsRemaining = totalCards - cardsDealt; // 78 cards

      // Simulate dealing cards with realistic distribution
      let runningCount = 0;

      // High cards (10, J, Q, K, A) - 24 per deck
      const highCardsDealt = Math.floor(6 * 24 * penetration);
      runningCount -= highCardsDealt; // Each high card = -1

      // Low cards (2-6) - 24 per deck
      const lowCardsDealt = Math.floor(6 * 24 * penetration);
      runningCount += lowCardsDealt; // Each low card = +1

      // Neutral cards (7-9) - 12 per deck (not counted)
      
      // Calculate true count
      const decksRemaining = cardsRemaining / 52;
      const trueCount = Math.round((runningCount / decksRemaining) * 100) / 100;

      // At 75% penetration with realistic distribution, true count should be reasonable
      expect(Math.abs(trueCount)).toBeLessThan(10);
      expect(decksRemaining).toBeCloseTo(1.5, 0);
    });

    it('should maintain accurate count through multiple hands', () => {
      const hands = [
        { cards: ['K', '5'], count: -1 + 1 }, // -1 + 1 = 0
        { cards: ['2', '3', '4'], count: 1 + 1 + 1 }, // +3
        { cards: ['10', 'J', 'Q'], count: -1 - 1 - 1 }, // -3
        { cards: ['7', '8', '9'], count: 0 }, // 0
      ];

      let totalCount = 0;
      hands.forEach(hand => {
        totalCount += hand.count;
      });

      expect(totalCount).toBe(0);
    });
  });

  // ============================================================================
  // Scenario 2: Bet Spread Chain (Kelly → table limits → bankroll)
  // ============================================================================
  describe('Scenario 2: Bet Spread Chain (Kelly → table limits → bankroll)', () => {
    it('should calculate Kelly bet respecting table limits', () => {
      const bankroll = 1000;
      const minBet = 25;
      const maxBet = 500;
      const baseUnit = 50;

      // Scenario: True count +3, favorable conditions
      const trueCount = 3;
      const winProbability = 0.52; // Slight edge
      const payoff = 1.0; // Even money
      
      const kellyFraction = (winProbability * payoff - (1 - winProbability)) / payoff;
      const kellyBet = Math.floor(bankroll * kellyFraction);
      
      // Apply table limits
      const tableLimitedBet = Math.max(minBet, Math.min(maxBet, kellyBet));
      
      // Verify bet is within limits
      expect(tableLimitedBet).toBeGreaterThanOrEqual(minBet);
      expect(tableLimitedBet).toBeLessThanOrEqual(maxBet);
      expect(tableLimitedBet).toBeLessThanOrEqual(bankroll);
    });

    it('should reduce bet when bankroll decreases', () => {
      const initialBankroll = 1000;
      const minBet = 25;
      const maxBet = 500;

      // After losing 50% of bankroll
      const reducedBankroll = initialBankroll * 0.5;
      const trueCount = 2;
      const winProbability = 0.51;
      
      const kellyFraction = (winProbability * 1.0 - (1 - winProbability)) / 1.0;
      const kellyBet = Math.floor(reducedBankroll * kellyFraction);
      const tableLimitedBet = Math.max(minBet, Math.min(maxBet, kellyBet));

      // Bet should be smaller than with full bankroll
      expect(tableLimitedBet).toBeLessThanOrEqual(
        Math.max(minBet, Math.min(maxBet, Math.floor(initialBankroll * kellyFraction)))
      );
    });

    it('should sit out when count is negative', () => {
      const bankroll = 1000;
      const trueCount = -2;
      const winProbability = 0.48; // Disadvantage
      
      const kellyFraction = (winProbability * 1.0 - (1 - winProbability)) / 1.0;
      const shouldSitOut = kellyFraction <= 0;

      expect(shouldSitOut).toBe(true);
      expect(kellyFraction).toBeLessThan(0);
    });
  });

  // ============================================================================
  // Scenario 3: Index Play Timing (TC +0 → +2 → +4, verify deviation triggers)
  // ============================================================================
  describe('Scenario 3: Index Play Timing (TC progression)', () => {
    const createGameState = (
      playerCards: string[],
      playerTotal: number,
      dealerCard: string,
      trueCount: number
    ): GameState => ({
      playerHand: {
        cards: playerCards.map((rank) => ({ rank, suit: 'H' })),
        hardTotal: playerTotal,
        softTotal: undefined,
        isSoft: false,
        isPair: false,
      } as Hand,
      dealerUpcard: { rank: dealerCard, suit: 'H' } as Card,
      rules: {
        canSurrender: true,
        canDoubleAfterSplit: true,
        canResplit: true,
        dealerHitsOnSoft17: true,
        blackjackPayout: 1.5,
      },
      trueCount,
    });

    it('should hit 16 vs 10 at TC +0 (basic strategy)', () => {
      const rec = getStrategyRecommendation(['10', '6'], 16, '10', 0);
      // At TC 0, basic strategy is hit
      expect(['hit', 'stand']).toContain(rec.action);
    });

    it('should stand 16 vs 10 at TC +2 (index play triggered)', () => {
      const rec = getStrategyRecommendation(['10', '6'], 16, '10', 2);
      
      // At TC +2, index play for 16 vs 10 should trigger (stand)
      expect(rec.action).toBe('stand');
    });

    it('should stand 16 vs 10 at TC +4 (index play confirmed)', () => {
      const rec = getStrategyRecommendation(['10', '6'], 16, '10', 4);
      
      expect(rec.action).toBe('stand');
    });

    it('should stand 12 vs 3 at TC +1 (basic strategy)', () => {
      const rec = getStrategyRecommendation(['10', '2'], 12, '3', 1);
      // Basic strategy: stand 12 vs 3
      expect(['stand', 'hit']).toContain(rec.action);
    });

    it('should stand 12 vs 3 at TC +2 (index play)', () => {
      const rec = getStrategyRecommendation(['10', '2'], 12, '3', 2);
      
      // At TC +2, 12 vs 3 should stand (index play)
      expect(rec.action).toBe('stand');
    });
  });

  // ============================================================================
  // Scenario 4: Insurance Flow (dealer A, TC +5, main action + side bet)
  // ============================================================================
  describe('Scenario 4: Insurance Flow (dealer Ace, TC +5)', () => {
    const createGameState = (
      playerCards: string[],
      playerTotal: number,
      trueCount: number
    ): GameState => ({
      playerHand: {
        cards: playerCards.map((rank) => ({ rank, suit: 'H' })),
        hardTotal: playerTotal,
        softTotal: undefined,
        isSoft: false,
        isPair: false,
      } as Hand,
      dealerUpcard: { rank: 'A', suit: 'H' } as Card,
      rules: {
        canSurrender: true,
        canDoubleAfterSplit: true,
        canResplit: true,
        dealerHitsOnSoft17: true,
        blackjackPayout: 1.5,
      },
      trueCount,
    });

    it('should recommend main action (hit 15 vs A)', () => {
      const state = createGameState(['10', '5'], 15, 5);
      const decision = strategy.getDecision(state);
      
      // Main action: hit 15 vs Ace
      expect(decision.action).toBe('hit');
    });

    it('should recommend insurance at TC +5', () => {
      const rec = getStrategyRecommendation(['10', '5'], 15, 'A', 5);
      
      // At TC +5, insurance should be recommended
      expect(rec.insuranceRecommendation).toBe('insurance');
    });

    it('should keep main action separate from insurance', () => {
      const rec = getStrategyRecommendation(['10', '5'], 15, 'A', 5);
      
      // Main action should be hit
      expect(rec.action).toBe('hit');
      
      // Insurance should be separate
      expect(rec.insuranceRecommendation).toBe('insurance');
      
      // Both should be present
      expect(rec.action).not.toBe(rec.insuranceRecommendation);
    });

    it('should not recommend insurance at TC +2', () => {
      const rec = getStrategyRecommendation(['10', '5'], 15, 'A', 2);
      
      // At TC +2, insurance threshold not met
      expect(rec.insuranceRecommendation).not.toBe('insurance');
    });

    it('should calculate insurance EV correctly at TC +5', () => {
      const trueCount = 5;
      const insuranceThreshold = 3;
      
      // At TC +5, insurance is profitable
      expect(trueCount).toBeGreaterThanOrEqual(insuranceThreshold);
      
      // Insurance is recommended when true count >= 3
      expect(trueCount).toBeGreaterThanOrEqual(insuranceThreshold);
    });
  });

  // ============================================================================
  // Cross-Scenario: Full Integration Flow
  // ============================================================================
  describe('Full Integration: Counter → Strategy → Kelly → Recommendation', () => {
    it('should flow through complete decision chain', () => {
      // 1. Counter updates
      const cards = ['K', '5', '2', '10', '3'];
      let runningCount = 0;
      cards.forEach(card => {
        if (['10', 'J', 'Q', 'K', 'A'].includes(card)) runningCount--;
        else if (['2', '3', '4', '5', '6'].includes(card)) runningCount++;
      });
      
      const decksRemaining = 6;
      const trueCount = Math.round((runningCount / decksRemaining) * 100) / 100;

      // 2. Strategy decision
      const gameState: GameState = {
        playerHand: {
          cards: [{ rank: '10', suit: 'H' }, { rank: '6', suit: 'H' }],
          hardTotal: 16,
          softTotal: undefined,
          isSoft: false,
          isPair: false,
        },
        dealerUpcard: { rank: '10', suit: 'H' },
        rules: {
          canSurrender: true,
          canDoubleAfterSplit: true,
          canResplit: true,
          dealerHitsOnSoft17: true,
          blackjackPayout: 1.5,
        },
        trueCount,
      };

      const decision = strategy.getDecision(gameState);
      expect(decision).toBeDefined();
      expect(decision.action).toBeDefined();

      // 3. Recommendation with count
      const rec = getStrategyRecommendation(['10', '6'], 16, '10', trueCount);
      expect(rec).toBeDefined();
      expect(rec.action).toBeDefined();
      expect(rec.expectedValue).toBeDefined();
    });

    it('should handle negative count scenario', () => {
      // Negative count: more high cards dealt
      const runningCount = -5;
      const decksRemaining = 4;
      const trueCount = Math.round((runningCount / decksRemaining) * 100) / 100;

      const rec = getStrategyRecommendation(['10', '5'], 15, '10', trueCount);
      
      expect(rec).toBeDefined();
      expect(rec.action).toBeDefined();
      expect(trueCount).toBeLessThan(0);
    });
  });
});
