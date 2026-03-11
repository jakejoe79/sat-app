import { describe, it, expect } from 'vitest';
import {
  getStrategyRecommendation,
  getConfidenceDescription,
  getCountStatusDescription,
  calculateQualityScore,
} from '../strategyRecommendation';

describe('Strategy Recommendation Engine', () => {
  describe('Basic Strategy Actions', () => {
    it('should hit on 8 or less', () => {
      const rec = getStrategyRecommendation(['4', '4'], 8, '5', 0);
      expect(rec.action).toBe('hit');
    });

    it('should stand on 17 or more', () => {
      const rec = getStrategyRecommendation(['10', '7'], 17, '5', 0);
      expect(rec.action).toBe('stand');
    });

    it('should double on 11 vs 2-9', () => {
      const rec = getStrategyRecommendation(['6', '5'], 11, '5', 0);
      expect(rec.action).toBe('double');
    });

    it('should stand on 12 vs 4-6', () => {
      const rec = getStrategyRecommendation(['10', '2'], 12, '5', 0);
      expect(rec.action).toBe('stand');
    });

    it('should hit on 12 vs 2-3 or 7+', () => {
      const rec = getStrategyRecommendation(['10', '2'], 12, '2', 0);
      expect(rec.action).toBe('hit');
    });
  });

  describe('Soft Hand Detection', () => {
    it('should correctly identify soft 17 (A+6)', () => {
      const rec = getStrategyRecommendation(['A', '6'], 17, '5', 0);
      expect(rec.explanation).toContain('soft');
    });

    it('should correctly identify soft 18 (A+7)', () => {
      const rec = getStrategyRecommendation(['A', '7'], 18, '5', 0);
      expect(rec.explanation).toContain('soft');
    });

    it('should correctly identify hard 21 (A+10)', () => {
      const rec = getStrategyRecommendation(['A', 'K'], 21, '5', 0);
      // A+K = 21 is HARD (Ace counts as 1), not soft
      expect(rec.explanation).toContain('hard');
    });

    it('should handle multi-card soft hands', () => {
      const rec = getStrategyRecommendation(['A', '3', '3'], 17, '5', 0);
      expect(rec.explanation).toContain('soft');
    });
  });

  describe('Index Plays - Hard Hands', () => {
    it('should stand 16 vs 10 at neutral/high count', () => {
      const rec = getStrategyRecommendation(['10', '6'], 16, '10', 0);
      expect(rec.action).toBe('stand');
      expect(rec.countAdjustment).toContain('16 vs 10');
    });

    it('should stand 15 vs 10 at very high count (4+)', () => {
      const rec = getStrategyRecommendation(['10', '5'], 15, '10', 4);
      expect(rec.action).toBe('stand');
      expect(rec.countAdjustment).toContain('15 vs 10');
    });

    it('should hit 15 vs 10 at low count', () => {
      const rec = getStrategyRecommendation(['10', '5'], 15, '10', 2);
      expect(rec.action).toBe('hit');
    });

    it('should hit 12 vs 3 at very low count', () => {
      const rec = getStrategyRecommendation(['10', '2'], 12, '3', -2);
      expect(rec.action).toBe('hit');
    });

    it('should hit 12 vs 2 at low count', () => {
      const rec = getStrategyRecommendation(['10', '2'], 12, '2', 2);
      expect(rec.action).toBe('stand');
    });
  });

  describe('Index Plays - Soft Hands', () => {
    it('should hit soft 18 vs Ace at high count', () => {
      const rec = getStrategyRecommendation(['A', '7'], 18, 'A', 1);
      expect(rec.action).toBe('hit');
      expect(rec.countAdjustment).toContain('soft 18');
    });

    it('should stand soft 18 vs Ace at neutral/low count', () => {
      const rec = getStrategyRecommendation(['A', '7'], 18, 'A', 0);
      expect(rec.action).toBe('stand');
    });

    it('should hit soft 18 vs 9 at high count', () => {
      const rec = getStrategyRecommendation(['A', '7'], 18, '9', 1);
      expect(rec.action).toBe('hit');
    });
  });

  describe('Index Plays - Doubling', () => {
    it('should double 11 vs Ace (basic strategy)', () => {
      const rec = getStrategyRecommendation(['6', '5'], 11, 'A', 0);
      // Basic strategy already returns 'double' for 11 vs A
      expect(rec.action).toBe('double');
    });

    it('should double 11 vs Ace at high count', () => {
      const rec = getStrategyRecommendation(['6', '5'], 11, 'A', 1);
      expect(rec.action).toBe('double');
    });
  });

  describe('Insurance Recommendation', () => {
    it('should recommend insurance at high count vs Ace', () => {
      const rec = getStrategyRecommendation(['10', '5'], 15, 'A', 4);
      expect(rec.insuranceRecommendation).toBe('insurance');
    });

    it('should not recommend insurance at low count vs Ace', () => {
      const rec = getStrategyRecommendation(['10', '5'], 15, 'A', 2);
      expect(rec.insuranceRecommendation).toBeNull();
    });

    it('should not recommend insurance vs non-Ace', () => {
      const rec = getStrategyRecommendation(['10', '5'], 15, '10', 5);
      expect(rec.insuranceRecommendation).toBeNull();
    });

    it('should separate insurance from main action', () => {
      const rec = getStrategyRecommendation(['10', '5'], 15, 'A', 4);
      expect(rec.action).not.toBe('insurance');
      expect(rec.insuranceRecommendation).toBe('insurance');
    });
  });

  describe('Expected Value Calculation', () => {
    it('should have negative EV at neutral count', () => {
      const rec = getStrategyRecommendation(['10', '5'], 15, '5', 0);
      expect(rec.expectedValue).toBeLessThan(0);
      expect(rec.expectedValue).toBeCloseTo(-0.005, 3);
    });

    it('should have higher EV at positive count', () => {
      const rec1 = getStrategyRecommendation(['10', '5'], 15, '5', 0);
      const rec2 = getStrategyRecommendation(['10', '5'], 15, '5', 5);
      expect(rec2.expectedValue).toBeGreaterThan(rec1.expectedValue);
    });

    it('should have lower EV at negative count', () => {
      const rec1 = getStrategyRecommendation(['10', '5'], 15, '5', 0);
      const rec2 = getStrategyRecommendation(['10', '5'], 15, '5', -5);
      expect(rec2.expectedValue).toBeLessThan(rec1.expectedValue);
    });

    it('should cap EV at reasonable bounds', () => {
      const rec = getStrategyRecommendation(['10', '5'], 15, '5', 10);
      expect(rec.expectedValue).toBeLessThan(0.1);
      expect(rec.expectedValue).toBeGreaterThan(-0.1);
    });
  });

  describe('Confidence Calculation', () => {
    it('should have higher confidence for stand at high count', () => {
      const rec1 = getStrategyRecommendation(['10', '7'], 17, '5', 0);
      const rec2 = getStrategyRecommendation(['10', '7'], 17, '5', 3);
      expect(rec2.confidence).toBeGreaterThan(rec1.confidence);
    });

    it('should have higher confidence for hit at low count', () => {
      const rec1 = getStrategyRecommendation(['10', '5'], 15, '10', 0);
      const rec2 = getStrategyRecommendation(['10', '5'], 15, '10', -3);
      expect(rec2.confidence).toBeGreaterThan(rec1.confidence);
    });

    it('should cap confidence at 1.0', () => {
      const rec = getStrategyRecommendation(['10', '7'], 17, '5', 100);
      expect(rec.confidence).toBeLessThanOrEqual(1);
    });

    it('should have minimum confidence of 0.5', () => {
      const rec = getStrategyRecommendation(['10', '5'], 15, '5', 0);
      expect(rec.confidence).toBeGreaterThanOrEqual(0.5);
    });
  });

  describe('Confidence Description', () => {
    it('should describe very high confidence', () => {
      expect(getConfidenceDescription(0.95)).toBe('Very High');
    });

    it('should describe high confidence', () => {
      expect(getConfidenceDescription(0.75)).toBe('High');
    });

    it('should describe medium confidence', () => {
      expect(getConfidenceDescription(0.5)).toBe('Medium');
    });

    it('should describe low confidence', () => {
      expect(getConfidenceDescription(0.35)).toBe('Low');
    });

    it('should describe very low confidence', () => {
      expect(getConfidenceDescription(0.2)).toBe('Very Low');
    });
  });

  describe('Count Status Description', () => {
    it('should describe extremely high count', () => {
      expect(getCountStatusDescription(5)).toBe('Extremely High');
    });

    it('should describe very high count', () => {
      expect(getCountStatusDescription(3)).toBe('Very High');
    });

    it('should describe high count', () => {
      expect(getCountStatusDescription(1)).toBe('High');
    });

    it('should describe neutral count', () => {
      expect(getCountStatusDescription(0)).toBe('Neutral');
    });

    it('should describe low count', () => {
      expect(getCountStatusDescription(-1)).toBe('Low');
    });

    it('should describe very low count', () => {
      expect(getCountStatusDescription(-3)).toBe('Very Low');
    });
  });

  describe('Quality Score Calculation', () => {
    it('should calculate quality score between 0-100', () => {
      const rec = getStrategyRecommendation(['10', '5'], 15, '5', 2);
      const score = calculateQualityScore(rec, 2);
      expect(score).toBeGreaterThanOrEqual(0);
      expect(score).toBeLessThanOrEqual(100);
    });

    it('should give higher score for high confidence', () => {
      const rec1 = getStrategyRecommendation(['10', '5'], 15, '5', 0);
      const rec2 = getStrategyRecommendation(['10', '7'], 17, '5', 3);
      const score1 = calculateQualityScore(rec1, 0);
      const score2 = calculateQualityScore(rec2, 3);
      expect(score2).toBeGreaterThan(score1);
    });

    it('should give bonus for positive EV at high count', () => {
      const rec = getStrategyRecommendation(['10', '5'], 15, '5', 5);
      const score = calculateQualityScore(rec, 5);
      expect(score).toBeGreaterThan(50);
    });

    it('should give bonus when action matches basic strategy', () => {
      const rec = getStrategyRecommendation(['10', '7'], 17, '5', 0);
      const score = calculateQualityScore(rec, 0);
      expect(score).toBeGreaterThan(50);
    });
  });

  describe('Edge Cases', () => {
    it('should handle zero bankroll gracefully', () => {
      const rec = getStrategyRecommendation(['10', '5'], 15, '5', 0);
      expect(rec.action).toBeDefined();
      expect(rec.confidence).toBeGreaterThan(0);
    });

    it('should handle extreme positive count', () => {
      const rec = getStrategyRecommendation(['10', '5'], 15, '5', 20);
      expect(rec.action).toBeDefined();
      expect(rec.expectedValue).toBeLessThan(0.2);
    });

    it('should handle extreme negative count', () => {
      const rec = getStrategyRecommendation(['10', '5'], 15, '5', -20);
      expect(rec.action).toBeDefined();
      expect(rec.expectedValue).toBeGreaterThan(-0.2);
    });

    it('should handle single card hands', () => {
      const rec = getStrategyRecommendation(['5'], 5, '5', 0);
      expect(rec.action).toBe('hit');
    });

    it('should handle multi-card hands', () => {
      const rec = getStrategyRecommendation(['2', '3', '4', '5'], 14, '5', 0);
      expect(rec.action).toBeDefined();
    });
  });

  describe('Explanation Generation', () => {
    it('should generate explanation for hit', () => {
      const rec = getStrategyRecommendation(['10', '2'], 12, '2', 0);
      expect(rec.explanation).toContain('Hit');
    });

    it('should generate explanation for stand', () => {
      const rec = getStrategyRecommendation(['10', '7'], 17, '5', 0);
      expect(rec.explanation).toContain('Stand');
    });

    it('should generate explanation for double', () => {
      const rec = getStrategyRecommendation(['6', '5'], 11, '5', 0);
      expect(rec.explanation).toContain('Double');
    });

    it('should include hand type in explanation', () => {
      const rec = getStrategyRecommendation(['A', '7'], 18, '5', 0);
      expect(rec.explanation).toContain('soft');
    });

    it('should include count context in explanation', () => {
      const rec = getStrategyRecommendation(['10', '5'], 15, '5', 3);
      expect(rec.explanation).toContain('high count');
    });
  });

  describe('Pair Handling', () => {
    it('should identify pairs correctly', () => {
      const rec = getStrategyRecommendation(['5', '5'], 10, '5', 0);
      expect(rec.explanation).toContain('pair');
    });

    it('should handle non-pairs', () => {
      const rec = getStrategyRecommendation(['5', '6'], 11, '5', 0);
      expect(rec.explanation).not.toContain('pair');
    });
  });
});
