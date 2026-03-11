// Strategy Recommendation Engine - no external dependencies needed

/**
 * Strategy Recommendation Engine
 * Combines basic strategy with Hi-Lo card counting adjustments
 */

export type StrategyAction = 'hit' | 'stand' | 'double' | 'split' | 'surrender' | 'insurance';

export interface StrategyRecommendation {
  action: StrategyAction;
  confidence: number; // 0-1 scale
  expectedValue: number; // EV per unit bet (-0.5% to +0.5%)
  explanation: string;
  countAdjustment: string; // How count affects the recommendation
  basicStrategyAction: StrategyAction;
  insuranceRecommendation?: 'insurance' | null; // Separate from main action
}

/**
 * Determine if hand is soft (Ace counted as 11)
 * Soft hand: Ace present AND total <= 21 when Ace counts as 11
 * Example: A+6 = 17 (soft), A+10 = 21 (hard, Ace counts as 1)
 * 
 * A hand is soft if:
 * 1. It contains an Ace
 * 2. The Ace can be counted as 11 without busting
 * 3. The total is NOT 21 (because A+10 = 21 means Ace counts as 1)
 */
function isSoftHand(cards: string[], total: number): boolean {
  const hasAce = cards.some((c) => c.toUpperCase() === 'A');
  if (!hasAce) return false;
  
  // A+10 = 21 is HARD (Ace counts as 1)
  if (total === 21) {
    // Check if this is A+10 (or A+K/Q/J)
    const nonAceTotal = cards
      .filter((c) => c.toUpperCase() !== 'A')
      .reduce((sum, card) => {
        const rank = card.toUpperCase();
        if (['J', 'Q', 'K'].includes(rank)) return sum + 10;
        return sum + parseInt(rank, 10);
      }, 0);
    
    if (nonAceTotal === 10) {
      return false; // A+10 = 21 is hard
    }
  }
  
  // Calculate hard total (all Aces as 1)
  let hardTotal = 0;
  for (const card of cards) {
    const rank = card.toUpperCase();
    if (rank === 'A') hardTotal += 1;
    else if (['J', 'Q', 'K'].includes(rank)) hardTotal += 10;
    else hardTotal += parseInt(rank, 10);
  }
  
  // Soft if hard total + 10 (making Ace count as 11) equals the given total
  return hardTotal + 10 === total;
}

/**
 * Determine if hand is a pair
 */
function isPair(cards: string[]): boolean {
  return cards.length === 2 && cards[0].toUpperCase() === cards[1].toUpperCase();
}

/**
 * Get strategy recommendation based on player hand, dealer card, and true count
 * Simplified version that works with basic parameters
 */
export function getStrategyRecommendation(
  playerCards: string[],
  playerTotal: number,
  dealerCard: string,
  trueCount: number
): StrategyRecommendation {
  // Get basic strategy recommendation (simplified lookup)
  const basicAction = getBasicStrategyAction(playerTotal, dealerCard);

  // Determine hand type
  const soft = isSoftHand(playerCards, playerTotal);
  const pair = isPair(playerCards);

  // Calculate confidence based on action certainty, not count magnitude
  let confidence = 0.5; // Base confidence
  
  if (basicAction === 'stand' && trueCount > 1) {
    confidence = Math.min(1, 0.5 + trueCount * 0.05);
  } else if (basicAction === 'hit' && trueCount < -1) {
    confidence = Math.min(1, 0.5 + Math.abs(trueCount) * 0.05);
  } else if (basicAction === 'double' && trueCount > 0) {
    confidence = Math.min(1, 0.5 + trueCount * 0.05);
  }

  // Calculate expected value per unit bet
  const baseEV = -0.005; // -0.5% (house edge)
  const countAdjustment = trueCount * 0.005; // +0.5% per true count
  const expectedValue = baseEV + countAdjustment;

  // Adjust recommendation based on count (index plays)
  let adjustedAction = basicAction;
  let countAdjustmentText = 'No adjustment';

  // Index play: 12-16 vs dealer 2-6 (stiff hands)
  if (playerTotal >= 12 && playerTotal <= 16 && ['2', '3', '4', '5', '6'].includes(dealerCard)) {
    if (basicAction === 'hit' && trueCount > 1) {
      adjustedAction = 'stand';
      countAdjustmentText = `High count (${trueCount}): Stand on stiff hand`;
    } else if (basicAction === 'stand' && trueCount < -1) {
      adjustedAction = 'hit';
      countAdjustmentText = `Low count (${trueCount}): Hit on stiff hand`;
    }
  }

  // Index play: 16 vs 10 (most common deviation)
  if (playerTotal === 16 && dealerCard === '10' && basicAction === 'hit') {
    if (trueCount >= 0) {
      adjustedAction = 'stand';
      countAdjustmentText = `Neutral/high count (${trueCount}): Stand 16 vs 10`;
    }
  }

  // Index play: 15 vs 10
  if (playerTotal === 15 && dealerCard === '10' && basicAction === 'hit') {
    if (trueCount >= 4) {
      adjustedAction = 'stand';
      countAdjustmentText = `Very high count (${trueCount}): Stand 15 vs 10`;
    }
  }

  // Index play: 12 vs 3 (stiff hand deviation)
  if (playerTotal === 12 && dealerCard === '3' && basicAction === 'stand') {
    if (trueCount < 2) {
      adjustedAction = 'hit';
      countAdjustmentText = `Low count (${trueCount}): Hit 12 vs 3`;
    }
  }

  // Index play: 12 vs 2 (stiff hand deviation)
  if (playerTotal === 12 && dealerCard === '2' && basicAction === 'stand') {
    if (trueCount < 3) {
      adjustedAction = 'hit';
      countAdjustmentText = `Low/neutral count (${trueCount}): Hit 12 vs 2`;
    }
  }

  // Index play: Double 11 vs Ace (rare but important)
  if (playerTotal === 11 && dealerCard === 'A' && basicAction === 'hit') {
    if (trueCount >= 1) {
      adjustedAction = 'double';
      countAdjustmentText = `High count (${trueCount}): Double 11 vs Ace`;
    }
  }

  // Index play: Soft 18 vs Ace (A+7)
  if (soft && playerTotal === 18 && dealerCard === 'A' && basicAction === 'stand') {
    if (trueCount > 0) {
      adjustedAction = 'hit';
      countAdjustmentText = `High count (${trueCount}): Hit soft 18 vs Ace`;
    }
  }

  // Index play: Soft 18 vs 9 (A+8)
  if (soft && playerTotal === 18 && dealerCard === '9' && basicAction === 'stand') {
    if (trueCount > 0) {
      adjustedAction = 'hit';
      countAdjustmentText = `High count (${trueCount}): Hit soft 18 vs 9`;
    }
  }

  // Insurance recommendation (separate from main action)
  let insuranceRecommendation: 'insurance' | null = null;
  if (dealerCard.toUpperCase() === 'A' && trueCount > 3) {
    insuranceRecommendation = 'insurance';
    if (countAdjustmentText !== 'No adjustment') {
      countAdjustmentText += ` | Insurance recommended`;
    } else {
      countAdjustmentText = `Insurance recommended at count ${trueCount}`;
    }
  }

  // Generate explanation
  const explanation = generateExplanation(
    adjustedAction,
    playerTotal,
    dealerCard,
    soft,
    pair,
    trueCount
  );

  return {
    action: adjustedAction,
    confidence,
    expectedValue,
    explanation,
    countAdjustment: countAdjustmentText,
    basicStrategyAction: basicAction,
    insuranceRecommendation,
  };
}

/**
 * Simplified basic strategy lookup (hard totals only)
 * For full strategy, integrate with BasicStrategy class
 */
function getBasicStrategyAction(playerTotal: number, dealerCard: string): StrategyAction {
  const dealer = dealerCard.toUpperCase();
  
  // Hard totals
  if (playerTotal <= 8) return 'hit';
  if (playerTotal === 9) return ['2', '3', '4', '5', '6'].includes(dealer) ? 'double' : 'hit';
  if (playerTotal === 10) return ['2', '3', '4', '5', '6', '7', '8', '9'].includes(dealer) ? 'double' : 'hit';
  if (playerTotal === 11) return 'double';
  if (playerTotal === 12) return ['4', '5', '6'].includes(dealer) ? 'stand' : 'hit';
  if (playerTotal >= 13 && playerTotal <= 16) return ['2', '3', '4', '5', '6'].includes(dealer) ? 'stand' : 'hit';
  if (playerTotal >= 17) return 'stand';
  
  return 'hit';
}

/**
 * Generate human-readable explanation for recommendation
 */
function generateExplanation(
  action: StrategyAction,
  playerTotal: number,
  dealerCard: string,
  soft: boolean,
  pair: boolean,
  trueCount: number
): string {
  const handType = pair ? 'pair' : soft ? 'soft' : 'hard';
  const countContext = trueCount > 0 ? 'high count' : trueCount < 0 ? 'low count' : 'neutral count';

  switch (action) {
    case 'hit':
      return `Hit ${handType} ${playerTotal} vs ${dealerCard} (${countContext})`;
    case 'stand':
      return `Stand ${handType} ${playerTotal} vs ${dealerCard} (${countContext})`;
    case 'double':
      return `Double ${handType} ${playerTotal} vs ${dealerCard} (${countContext})`;
    case 'split':
      return `Split ${handType} vs ${dealerCard} (${countContext})`;
    case 'surrender':
      return `Surrender ${handType} ${playerTotal} vs ${dealerCard} (${countContext})`;
    case 'insurance':
      return `Take insurance vs ${dealerCard} (${countContext})`;
    default:
      return `${action} ${handType} ${playerTotal} vs ${dealerCard}`;
  }
}

/**
 * Get confidence level description
 */
export function getConfidenceDescription(confidence: number): string {
  if (confidence >= 0.9) return 'Very High';
  if (confidence >= 0.7) return 'High';
  if (confidence >= 0.5) return 'Medium';
  if (confidence >= 0.3) return 'Low';
  return 'Very Low';
}

/**
 * Get count status description
 */
export function getCountStatusDescription(trueCount: number): string {
  if (trueCount > 4) return 'Extremely High';
  if (trueCount > 2) return 'Very High';
  if (trueCount > 0) return 'High';
  if (trueCount < -2) return 'Very Low';
  if (trueCount < 0) return 'Low';
  return 'Neutral';
}

/**
 * Calculate recommendation quality score (0-100)
 */
export function calculateQualityScore(
  recommendation: StrategyRecommendation,
  trueCount: number
): number {
  let score = 50; // Base score

  // Confidence bonus
  score += recommendation.confidence * 30;

  // Count alignment bonus
  if (trueCount > 0 && recommendation.expectedValue > 0) {
    score += 10;
  }

  // Action alignment bonus
  if (recommendation.action === recommendation.basicStrategyAction) {
    score += 5;
  }

  return Math.min(100, Math.max(0, score));
}
