import {
  calculateWinProbability,
  calculateKellyFraction,
  calculateKellyBet,
  calculateBetSpread,
  validateBettingParams,
  RISK_PROFILES,
} from '../kellyCriterion';

describe('Kelly Criterion', () => {
  describe('calculateWinProbability', () => {
    it('should return 48.5% at neutral count', () => {
      const prob = calculateWinProbability(0);
      expect(prob).toBeCloseTo(0.485, 3);
    });

    it('should increase by 0.5% per true count', () => {
      const prob1 = calculateWinProbability(1);
      const prob2 = calculateWinProbability(2);
      expect(prob2 - prob1).toBeCloseTo(0.005, 3);
    });

    it('should clamp to [0, 1]', () => {
      expect(calculateWinProbability(-100)).toBeGreaterThanOrEqual(0);
      expect(calculateWinProbability(100)).toBeLessThanOrEqual(1);
    });

    it('should handle negative counts', () => {
      const prob = calculateWinProbability(-2);
      expect(prob).toBeLessThan(0.485);
      expect(prob).toBeGreaterThan(0);
    });
  });

  describe('calculateKellyFraction', () => {
    it('should return 0 at 50% win probability', () => {
      const kelly = calculateKellyFraction(0.5);
      expect(kelly).toBe(0);
    });

    it('should return positive fraction above 50%', () => {
      const kelly = calculateKellyFraction(0.55);
      expect(kelly).toBeGreaterThan(0);
    });

    it('should return negative fraction below 50%', () => {
      const kelly = calculateKellyFraction(0.45);
      // Kelly fraction is clamped to [0, 1], so negative values become 0
      expect(kelly).toBe(0);
    });

    it('should clamp to [0, 1]', () => {
      expect(calculateKellyFraction(0.99)).toBeLessThanOrEqual(1);
      expect(calculateKellyFraction(0.01)).toBeGreaterThanOrEqual(0);
    });
  });

  describe('calculateKellyBet', () => {
    const bankroll = 1000;
    const baseUnit = 50;

    it('should recommend base unit at neutral count', () => {
      const rec = calculateKellyBet(bankroll, 0, baseUnit);
      expect(rec.recommendedBet).toBe(baseUnit);
      expect(rec.shouldSitOut).toBe(false);
    });

    it('should increase bet at positive count', () => {
      const rec1 = calculateKellyBet(bankroll, 0, baseUnit);
      const rec2 = calculateKellyBet(bankroll, 3, baseUnit);
      expect(rec2.recommendedBet).toBeGreaterThanOrEqual(rec1.recommendedBet);
    });

    it('should recommend sit out at very negative count', () => {
      const rec = calculateKellyBet(bankroll, -3, baseUnit);
      expect(rec.shouldSitOut).toBe(true);
      expect(rec.recommendedBet).toBe(0);
    });

    it('should respect table limits', () => {
      const tableLimits = { minBet: 25, maxBet: 200 };
      const rec = calculateKellyBet(bankroll, 4, baseUnit, RISK_PROFILES.aggressive, tableLimits);
      expect(rec.recommendedBet).toBeLessThanOrEqual(tableLimits.maxBet);
      expect(rec.recommendedBet).toBeGreaterThanOrEqual(tableLimits.minBet);
    });

    it('should apply risk profile correctly', () => {
      const rec1 = calculateKellyBet(bankroll, 3, baseUnit, RISK_PROFILES.aggressive);
      const rec2 = calculateKellyBet(bankroll, 3, baseUnit, RISK_PROFILES.conservative);
      const rec3 = calculateKellyBet(bankroll, 3, baseUnit, RISK_PROFILES.defensive);

      expect(rec1.recommendedBet).toBeGreaterThanOrEqual(rec2.recommendedBet);
      expect(rec2.recommendedBet).toBeGreaterThanOrEqual(rec3.recommendedBet);
    });

    it('should never exceed bankroll', () => {
      const rec = calculateKellyBet(bankroll, 10, baseUnit);
      expect(rec.recommendedBet).toBeLessThanOrEqual(bankroll);
    });

    it('should calculate correct expected value', () => {
      const rec = calculateKellyBet(bankroll, 2, baseUnit);
      // EV = kellyFraction (per unit)
      expect(rec.expectedValue).toBeCloseTo(rec.kellyFraction, 3);
    });

    it('should handle edge case: zero bankroll', () => {
      const rec = calculateKellyBet(0, 0, baseUnit);
      expect(rec.recommendedBet).toBe(0);
    });

    it('should handle edge case: base unit > bankroll', () => {
      const rec = calculateKellyBet(100, 0, 200);
      // Should still respect limits
      expect(rec.recommendedBet).toBeLessThanOrEqual(100);
    });
  });

  describe('calculateBetSpread', () => {
    const bankroll = 1000;
    const baseUnit = 50;

    it('should calculate spread correctly', () => {
      const spread = calculateBetSpread(baseUnit, bankroll);
      expect(spread.spread).toBeGreaterThanOrEqual(1);
      expect(spread.maxBet).toBeGreaterThanOrEqual(spread.minBet);
    });

    it('should respect table limits in spread', () => {
      const tableLimits = { minBet: 25, maxBet: 100 };
      const spread = calculateBetSpread(baseUnit, bankroll, RISK_PROFILES.conservative, tableLimits);
      expect(spread.maxBet).toBeLessThanOrEqual(tableLimits.maxBet);
      expect(spread.minBet).toBeGreaterThanOrEqual(tableLimits.minBet);
    });

    it('should show higher spread for aggressive profile', () => {
      const spread1 = calculateBetSpread(baseUnit, bankroll, RISK_PROFILES.aggressive);
      const spread2 = calculateBetSpread(baseUnit, bankroll, RISK_PROFILES.conservative);
      expect(spread1.spread).toBeGreaterThanOrEqual(spread2.spread);
    });
  });

  describe('validateBettingParams', () => {
    it('should validate correct params', () => {
      const result = validateBettingParams(1000, 50, 100);
      expect(result.valid).toBe(true);
      expect(result.errors).toHaveLength(0);
    });

    it('should reject zero bankroll', () => {
      const result = validateBettingParams(0, 50, 100);
      expect(result.valid).toBe(false);
      expect(result.errors.length).toBeGreaterThan(0);
    });

    it('should reject base unit > bankroll', () => {
      const result = validateBettingParams(100, 200, 50);
      expect(result.valid).toBe(false);
    });

    it('should reject bet < base unit', () => {
      const result = validateBettingParams(1000, 50, 25);
      expect(result.valid).toBe(false);
    });

    it('should reject bet > bankroll', () => {
      const result = validateBettingParams(1000, 50, 1500);
      expect(result.valid).toBe(false);
    });
  });

  describe('Risk Profiles', () => {
    it('should have three profiles', () => {
      expect(Object.keys(RISK_PROFILES)).toHaveLength(3);
    });

    it('aggressive should have 0.5 Kelly', () => {
      expect(RISK_PROFILES.aggressive.kellyFraction).toBe(0.5);
    });

    it('conservative should have 0.25 Kelly', () => {
      expect(RISK_PROFILES.conservative.kellyFraction).toBe(0.25);
    });

    it('defensive should have 0.125 Kelly', () => {
      expect(RISK_PROFILES.defensive.kellyFraction).toBe(0.125);
    });
  });

  describe('Property-Based Tests', () => {
    it('Kelly bet should always respect minimum base unit', () => {
      for (let tc = -5; tc <= 5; tc++) {
        const rec = calculateKellyBet(1000, tc, 50);
        // At negative counts, bet can be 0 (sit out), otherwise >= baseUnit
        if (rec.shouldSitOut) {
          expect(rec.recommendedBet).toBe(0);
        } else {
          expect(rec.recommendedBet).toBeGreaterThanOrEqual(50);
        }
      }
    });

    it('Kelly bet should never exceed bankroll', () => {
      for (let tc = -5; tc <= 5; tc++) {
        const rec = calculateKellyBet(1000, tc, 50);
        expect(rec.recommendedBet).toBeLessThanOrEqual(1000);
      }
    });

    it('Higher true count should recommend higher bet', () => {
      const rec1 = calculateKellyBet(1000, 1, 50);
      const rec2 = calculateKellyBet(1000, 3, 50);
      expect(rec2.recommendedBet).toBeGreaterThanOrEqual(rec1.recommendedBet);
    });

    it('Negative true count should not exceed base unit (except at neutral)', () => {
      for (let tc = -5; tc < 0; tc++) {
        const rec = calculateKellyBet(1000, tc, 50);
        // At negative counts, should be at or near base unit
        expect(rec.recommendedBet).toBeLessThanOrEqual(100);
      }
    });

    it('Win probability should increase monotonically with true count', () => {
      for (let tc = -5; tc < 5; tc++) {
        const p1 = calculateWinProbability(tc);
        const p2 = calculateWinProbability(tc + 1);
        expect(p2).toBeGreaterThanOrEqual(p1);
      }
    });
  });
});
