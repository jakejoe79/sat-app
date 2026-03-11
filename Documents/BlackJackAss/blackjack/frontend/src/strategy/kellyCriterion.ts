/**
 * Kelly Criterion Betting Calculator
 * Calculates optimal bet sizing based on bankroll and win probability
 * 
 * Kelly Formula: f = (bp - q) / b
 * where:
 *   f = fraction of bankroll to bet
 *   b = odds (1:1 in blackjack)
 *   p = probability of winning
 *   q = probability of losing (1 - p)
 * 
 * For blackjack with Hi-Lo counting:
 * - Base win probability ≈ 48.5% (house edge ~0.5%)
 * - Each +1 true count ≈ +0.5% player advantage
 */

export interface RiskProfile {
  name: 'aggressive' | 'conservative' | 'defensive';
  kellyFraction: number; // 0.5, 0.25, 0.125
}

export interface TableLimits {
  minBet: number;
  maxBet: number;
}

export interface BettingRecommendation {
  baseUnit: number;
  recommendedBet: number;
  trueCount: number;
  winProbability: number;
  kellyFraction: number;
  expectedValue: number;
  shouldSitOut: boolean; // true if negative count and no edge
}

/**
 * Calculate win probability from true count
 * Base: 48.5% (house edge ~0.5%)
 * Adjustment: +0.5% per true count point
 */
export function calculateWinProbability(trueCount: number): number {
  const baseWinRate = 0.485; // 48.5%
  const countAdjustment = trueCount * 0.005; // +0.5% per true count
  const winProbability = baseWinRate + countAdjustment;
  
  // Clamp between 0 and 1
  return Math.max(0, Math.min(1, winProbability));
}

/**
 * Calculate Kelly fraction
 * f = (bp - q) / b
 * For blackjack (1:1 odds): f = 2p - 1
 */
export function calculateKellyFraction(winProbability: number): number {
  // Kelly formula for 1:1 odds
  const kellyFraction = 2 * winProbability - 1;
  
  // Clamp to [0, 1]
  return Math.max(0, Math.min(1, kellyFraction));
}

/**
 * Calculate recommended bet using Kelly Criterion
 * @param bankroll - Player's current bankroll
 * @param trueCount - Current true count
 * @param baseUnit - Minimum bet unit
 * @param riskProfile - Risk profile (aggressive/conservative/defensive)
 * @param tableLimits - Table min/max bet constraints
 */
export function calculateKellyBet(
  bankroll: number,
  trueCount: number,
  baseUnit: number,
  riskProfile: RiskProfile = { name: 'conservative', kellyFraction: 0.25 },
  tableLimits: TableLimits = { minBet: baseUnit, maxBet: bankroll }
): BettingRecommendation {
  // Calculate win probability from true count
  const winProbability = calculateWinProbability(trueCount);

  // Calculate Kelly fraction
  const kellyFraction = calculateKellyFraction(winProbability);

  // Apply risk profile fraction
  const conservativeKelly = kellyFraction * riskProfile.kellyFraction;

  // Determine if should sit out (negative count, no edge)
  const shouldSitOut = trueCount < -2 && kellyFraction <= 0;

  // Calculate recommended bet
  let recommendedBet = shouldSitOut ? 0 : Math.floor(bankroll * conservativeKelly);

  // Ensure bet respects table limits
  recommendedBet = Math.max(tableLimits.minBet, recommendedBet);
  recommendedBet = Math.min(tableLimits.maxBet, recommendedBet);

  // If should sit out, override to 0
  if (shouldSitOut) {
    recommendedBet = 0;
  }

  // Calculate expected value per unit bet
  // EV = p*(+1) + (1-p)*(-1) = 2p - 1 = kellyFraction
  const expectedValue = kellyFraction;

  return {
    baseUnit,
    recommendedBet,
    trueCount,
    winProbability,
    kellyFraction: conservativeKelly,
    expectedValue,
    shouldSitOut,
  };
}

/**
 * Risk profile presets
 */
export const RISK_PROFILES: Record<string, RiskProfile> = {
  aggressive: { name: 'aggressive', kellyFraction: 0.5 }, // 1/2 Kelly
  conservative: { name: 'conservative', kellyFraction: 0.25 }, // 1/4 Kelly
  defensive: { name: 'defensive', kellyFraction: 0.125 }, // 1/8 Kelly
};

/**
 * Get betting advice based on true count
 */
export function getBettingAdvice(trueCount: number): string {
  if (trueCount <= -2) {
    return 'Minimum bet - dealer advantage';
  } else if (trueCount < 0) {
    return 'Reduce bet - slight dealer advantage';
  } else if (trueCount === 0) {
    return 'Base unit - neutral count';
  } else if (trueCount < 2) {
    return 'Slight increase - small player advantage';
  } else if (trueCount < 4) {
    return 'Increase bet - moderate player advantage';
  } else {
    return 'Maximum bet - strong player advantage';
  }
}

/**
 * Calculate optimal bet spread (ratio between min and max bets)
 * Typical spread: 1:8 to 1:12 for advantage play
 */
export function calculateBetSpread(
  baseUnit: number,
  bankroll: number,
  riskProfile: RiskProfile = RISK_PROFILES.conservative,
  tableLimits: TableLimits = { minBet: baseUnit, maxBet: bankroll },
  maxTrueCount: number = 4
): {
  minBet: number;
  maxBet: number;
  spread: number;
} {
  const minBet = Math.max(baseUnit, tableLimits.minBet);

  // Calculate max bet at high true count
  const maxRecommendation = calculateKellyBet(
    bankroll,
    maxTrueCount,
    baseUnit,
    riskProfile,
    tableLimits
  );
  const maxBet = maxRecommendation.recommendedBet;

  const spread = maxBet > 0 ? maxBet / minBet : 1;

  return {
    minBet,
    maxBet,
    spread,
  };
}

/**
 * Validate betting parameters
 */
export function validateBettingParams(
  bankroll: number,
  baseUnit: number,
  recommendedBet: number
): {
  valid: boolean;
  errors: string[];
} {
  const errors: string[] = [];
  
  if (bankroll <= 0) {
    errors.push('Bankroll must be positive');
  }
  
  if (baseUnit <= 0) {
    errors.push('Base unit must be positive');
  }
  
  if (baseUnit > bankroll) {
    errors.push('Base unit cannot exceed bankroll');
  }
  
  if (recommendedBet < baseUnit) {
    errors.push('Recommended bet cannot be less than base unit');
  }
  
  if (recommendedBet > bankroll) {
    errors.push('Recommended bet cannot exceed bankroll');
  }
  
  return {
    valid: errors.length === 0,
    errors,
  };
}
