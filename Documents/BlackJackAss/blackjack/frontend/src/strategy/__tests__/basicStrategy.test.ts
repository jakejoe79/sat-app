import { describe, it, expect } from 'vitest';
import { BasicStrategy } from '../basicStrategy';
import { GameState, Hand, Card } from '../types';

describe('Basic Strategy Engine', () => {
  const strategy = new BasicStrategy();

  // Helper to create a game state
  const createGameState = (
    playerCards: string[],
    playerTotal: number,
    dealerCard: string,
    isSoft: boolean = false,
    isPair: boolean = false
  ): GameState => ({
    playerHand: {
      cards: playerCards.map((rank) => ({ rank, suit: 'H' })),
      hardTotal: playerTotal,
      softTotal: isSoft ? playerTotal : undefined,
      isSoft,
      isPair,
    } as Hand,
    dealerUpcard: { rank: dealerCard, suit: 'H' } as Card,
    rules: { 
      canSurrender: true,
      canDoubleAfterSplit: true,
      canResplit: true,
      dealerHitsOnSoft17: true,
      blackjackPayout: 1.5
    },
    trueCount: 0,
  } as GameState);

  describe('Hard Totals', () => {
    it('should hit on 5-8', () => {
      for (let total = 5; total <= 8; total++) {
        const state = createGameState(['2', '3'], total, '5');
        const decision = strategy.getDecision(state);
        expect(decision.action).toBe('hit');
      }
    });

    it('should double on 9 vs 2-6', () => {
      for (const dealer of ['2', '3', '4', '5', '6']) {
        const state = createGameState(['4', '5'], 9, dealer);
        const decision = strategy.getDecision(state);
        expect(decision.action).toBe('double');
      }
    });

    it('should hit on 9 vs 7+', () => {
      for (const dealer of ['7', '8', '9', '10', 'A']) {
        const state = createGameState(['4', '5'], 9, dealer);
        const decision = strategy.getDecision(state);
        expect(decision.action).toBe('hit');
      }
    });

    it('should double on 10 vs 2-9', () => {
      for (const dealer of ['2', '3', '4', '5', '6', '7', '8', '9']) {
        const state = createGameState(['5', '5'], 10, dealer);
        const decision = strategy.getDecision(state);
        expect(decision.action).toBe('double');
      }
    });

    it('should hit on 10 vs 10 or A', () => {
      for (const dealer of ['10', 'A']) {
        const state = createGameState(['5', '5'], 10, dealer);
        const decision = strategy.getDecision(state);
        expect(decision.action).toBe('hit');
      }
    });

    it('should always double on 11', () => {
      for (const dealer of ['2', '3', '4', '5', '6', '7', '8', '9', '10', 'A']) {
        const state = createGameState(['6', '5'], 11, dealer);
        const decision = strategy.getDecision(state);
        expect(decision.action).toBe('double');
      }
    });

    it('should stand on 12 vs 4-6', () => {
      for (const dealer of ['4', '5', '6']) {
        const state = createGameState(['10', '2'], 12, dealer);
        const decision = strategy.getDecision(state);
        expect(decision.action).toBe('stand');
      }
    });

    it('should hit on 12 vs 2-3 or 7+', () => {
      for (const dealer of ['2', '3', '7', '8', '9', '10', 'A']) {
        const state = createGameState(['10', '2'], 12, dealer);
        const decision = strategy.getDecision(state);
        expect(decision.action).toBe('hit');
      }
    });

    it('should stand on 13-16 vs 2-6', () => {
      for (let total = 13; total <= 16; total++) {
        for (const dealer of ['2', '3', '4', '5', '6']) {
          const state = createGameState(['10', '3'], total, dealer);
          const decision = strategy.getDecision(state);
          expect(decision.action).toBe('stand');
        }
      }
    });

    it('should hit on 13-16 vs 7-A (except surrender)', () => {
      for (let total = 13; total <= 16; total++) {
        for (const dealer of ['7', '8']) {
          const state = createGameState(['10', '3'], total, dealer);
          const decision = strategy.getDecision(state);
          expect(decision.action).toBe('hit');
        }
      }
    });

    it('should always stand on 17+', () => {
      for (let total = 17; total <= 21; total++) {
        for (const dealer of ['2', '3', '4', '5', '6', '7', '8', '9', '10', 'A']) {
          const state = createGameState(['10', '7'], total, dealer);
          const decision = strategy.getDecision(state);
          expect(decision.action).toBe('stand');
        }
      }
    });
  });

  describe('Surrender', () => {
    it('should surrender 15 vs 10', () => {
      const state = createGameState(['10', '5'], 15, '10');
      const decision = strategy.getDecision(state);
      expect(decision.action).toBe('surrender');
    });

    it('should surrender 16 vs 9, 10, A', () => {
      for (const dealer of ['9', '10', 'A']) {
        const state = createGameState(['10', '6'], 16, dealer);
        const decision = strategy.getDecision(state);
        expect(decision.action).toBe('surrender');
      }
    });

    it('should not surrender when canSurrender is false', () => {
      const state = createGameState(['10', '5'], 15, '10');
      // Explicitly set canSurrender to false
      state.rules.canSurrender = false;
      const decision = strategy.getDecision(state);
      // Should hit instead of surrender
      expect(decision.action).toBe('hit');
    });
  });

  describe('Soft Totals', () => {
    it('should hit soft 13-16 vs 7+', () => {
      for (let total = 13; total <= 16; total++) {
        for (const dealer of ['7', '8', '9', '10', 'A']) {
          // For soft hands, we need to pass the correct softTotal
          // A+2=13 (soft), A+3=14 (soft), A+4=15 (soft), A+5=16 (soft)
          const state = createGameState(['A', String(total - 11)], total, dealer, true);
          const decision = strategy.getDecision(state);
          expect(decision.action).toBe('hit');
        }
      }
    });

    it('should double soft 13-16 vs 4-6', () => {
      for (let total = 13; total <= 16; total++) {
        for (const dealer of ['4', '5', '6']) {
          const state = createGameState(['A', '5'], total, dealer, true);
          const decision = strategy.getDecision(state);
          expect(decision.action).toBe('double');
        }
      }
    });

    it('should double soft 17 vs 2-6', () => {
      for (const dealer of ['2', '3', '4', '5', '6']) {
        const state = createGameState(['A', '6'], 17, dealer, true);
        const decision = strategy.getDecision(state);
        expect(decision.action).toBe('double');
      }
    });

    it('should stand soft 18 vs 2, 7-8', () => {
      for (const dealer of ['2', '7', '8']) {
        const state = createGameState(['A', '7'], 18, dealer, true);
        const decision = strategy.getDecision(state);
        expect(decision.action).toBe('stand');
      }
    });

    it('should double soft 18 vs 3-6', () => {
      for (const dealer of ['3', '4', '5', '6']) {
        const state = createGameState(['A', '7'], 18, dealer, true);
        const decision = strategy.getDecision(state);
        expect(decision.action).toBe('double');
      }
    });

    it('should hit soft 18 vs 9-10, A', () => {
      for (const dealer of ['9', '10', 'A']) {
        const state = createGameState(['A', '7'], 18, dealer, true);
        const decision = strategy.getDecision(state);
        expect(decision.action).toBe('hit');
      }
    });

    it('should always stand soft 19+', () => {
      for (let total = 19; total <= 21; total++) {
        for (const dealer of ['2', '3', '4', '5', '6', '7', '8', '9', '10', 'A']) {
          const state = createGameState(['A', '8'], total, dealer, true);
          const decision = strategy.getDecision(state);
          expect(decision.action).toBe('stand');
        }
      }
    });
  });

  describe('Pairs', () => {
    it('should always split Aces', () => {
      for (const dealer of ['2', '3', '4', '5', '6', '7', '8', '9', '10', 'A']) {
        // A,A is a pair with hardTotal=12 (before split), but isPair=true
        const state = createGameState(['A', 'A'], 12, dealer, false, true);
        // Ensure isPair is explicitly set
        state.playerHand.isPair = true;
        const decision = strategy.getDecision(state);
        expect(decision.action).toBe('split');
      }
    });

    it('should split 2s on 3-7', () => {
      for (const dealer of ['3', '4', '5', '6', '7']) {
        const state = createGameState(['2', '2'], 4, dealer, false, true);
        const decision = strategy.getDecision(state);
        expect(decision.action).toBe('split');
      }
    });

    it('should hit 2s on 2, 8+', () => {
      for (const dealer of ['2', '8', '9', '10', 'A']) {
        const state = createGameState(['2', '2'], 4, dealer, false, true);
        const decision = strategy.getDecision(state);
        expect(decision.action).toBe('hit');
      }
    });

    it('should split 8s always', () => {
      for (const dealer of ['2', '3', '4', '5', '6', '7', '8', '9', '10', 'A']) {
        // 8,8 is a pair with hardTotal=16, but isPair=true
        const state = createGameState(['8', '8'], 16, dealer, false, true);
        const decision = strategy.getDecision(state);
        expect(decision.action).toBe('split');
      }
    });

    it('should never split 10s', () => {
      for (const dealer of ['2', '3', '4', '5', '6', '7', '8', '9', '10', 'A']) {
        const state = createGameState(['10', '10'], 20, dealer, false, true);
        const decision = strategy.getDecision(state);
        expect(decision.action).toBe('stand');
      }
    });

    it('should double 5s (not split)', () => {
      for (const dealer of ['2', '3', '4', '5', '6', '7', '8', '9', '10', 'A']) {
        const state = createGameState(['5', '5'], 10, dealer, false, true);
        const decision = strategy.getDecision(state);
        expect(decision.action).toBe('double');
      }
    });

    it('should split 9s on 2-6, 8-9', () => {
      for (const dealer of ['2', '3', '4', '5', '6', '8', '9']) {
        const state = createGameState(['9', '9'], 18, dealer, false, true);
        const decision = strategy.getDecision(state);
        expect(decision.action).toBe('split');
      }
    });

    it('should stand 9s on 7, 10, A', () => {
      for (const dealer of ['7', '10', 'A']) {
        const state = createGameState(['9', '9'], 18, dealer, false, true);
        const decision = strategy.getDecision(state);
        expect(decision.action).toBe('stand');
      }
    });
  });

  describe('Confidence Levels', () => {
    it('should have high confidence for basic strategy decisions', () => {
      const state = createGameState(['10', '7'], 17, '5');
      const decision = strategy.getDecision(state);
      expect(decision.confidence).toBeGreaterThanOrEqual(0.95);
    });

    it('should have very high confidence for pairs', () => {
      const state = createGameState(['8', '8'], 16, '5', false, true);
      const decision = strategy.getDecision(state);
      expect(decision.confidence).toBeGreaterThanOrEqual(0.97);
    });

    it('should have high confidence for soft hands', () => {
      const state = createGameState(['A', '7'], 18, '5', true);
      const decision = strategy.getDecision(state);
      expect(decision.confidence).toBeGreaterThanOrEqual(0.95);
    });
  });

  describe('Explanation Generation', () => {
    it('should generate explanation for hit', () => {
      const state = createGameState(['10', '2'], 12, '2');
      const decision = strategy.getDecision(state);
      expect(decision.explanation).toContain('Hit');
    });

    it('should generate explanation for stand', () => {
      const state = createGameState(['10', '7'], 17, '5');
      const decision = strategy.getDecision(state);
      expect(decision.explanation).toContain('Stand');
    });

    it('should generate explanation for double', () => {
      const state = createGameState(['6', '5'], 11, '5');
      const decision = strategy.getDecision(state);
      expect(decision.explanation).toContain('Double');
    });

    it('should generate explanation for split', () => {
      const state = createGameState(['8', '8'], 16, '5', false, true);
      const decision = strategy.getDecision(state);
      expect(decision.explanation).toContain('Split');
    });

    it('should generate explanation for surrender', () => {
      const state = createGameState(['10', '6'], 16, '10');
      const decision = strategy.getDecision(state);
      expect(decision.explanation).toContain('Surrender');
    });
  });

  describe('Edge Cases', () => {
    it('should handle 21 (blackjack)', () => {
      const state = createGameState(['10', 'A'], 21, '5');
      const decision = strategy.getDecision(state);
      expect(decision.action).toBe('stand');
    });

    it('should handle dealer Ace correctly', () => {
      const state = createGameState(['10', '7'], 17, 'A');
      const decision = strategy.getDecision(state);
      expect(decision.action).toBe('stand');
    });

    it('should handle dealer 10 correctly', () => {
      const state = createGameState(['10', '6'], 16, '10');
      const decision = strategy.getDecision(state);
      expect(decision.action).toBe('surrender');
    });

    it('should handle multi-card hands', () => {
      const state = createGameState(['2', '3', '4', '5'], 14, '5');
      const decision = strategy.getDecision(state);
      expect(decision.action).toBe('stand');
    });
  });

  describe('Dealer Comparison Logic', () => {
    it('should correctly compare dealer 10 vs 7 (not lexicographic)', () => {
      // This tests the fix for string comparison bug
      const state = createGameState(['10', '2'], 12, '10');
      const decision = strategy.getDecision(state);
      // 12 vs 10: dealer is strong (10 >= 7), so hit
      expect(decision.action).toBe('hit');
    });

    it('should correctly compare dealer 2 vs 7', () => {
      const state = createGameState(['10', '2'], 12, '2');
      const decision = strategy.getDecision(state);
      // 12 vs 2: basic strategy says hit (dealer 2 is weak but 12 is stiff)
      expect(decision.action).toBe('hit');
    });

    it('should correctly compare dealer 7 vs 7', () => {
      const state = createGameState(['10', '2'], 12, '7');
      const decision = strategy.getDecision(state);
      // 12 vs 7: dealer is strong (7 >= 7), so hit
      expect(decision.action).toBe('hit');
    });
  });

  describe('Soft Hand Detection', () => {
    it('should correctly identify soft 17 (A+6)', () => {
      const state = createGameState(['A', '6'], 17, '5', true);
      const decision = strategy.getDecision(state);
      expect(decision.explanation).toContain('soft');
    });

    it('should correctly identify soft 18 (A+7)', () => {
      const state = createGameState(['A', '7'], 18, '5', true);
      const decision = strategy.getDecision(state);
      expect(decision.explanation).toContain('soft');
    });

    it('should correctly identify hard 21 (A+10)', () => {
      const state = createGameState(['A', '10'], 21, '5', false);
      const decision = strategy.getDecision(state);
      // A+10 = 21 is HARD (Ace counts as 1), not soft
      expect(decision.explanation).toContain('hard');
    });
  });

  describe('Pair Detection', () => {
    it('should correctly identify pairs', () => {
      const state = createGameState(['5', '5'], 10, '5', false, true);
      const decision = strategy.getDecision(state);
      expect(decision.explanation).toContain('5s');
    });

    it('should handle 10-value pairs (10, J, Q, K)', () => {
      const state = createGameState(['10', '10'], 20, '5', false, true);
      const decision = strategy.getDecision(state);
      expect(decision.action).toBe('stand');
    });
  });
});
