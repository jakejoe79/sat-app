import React, { useMemo } from 'react';
import { useGameStore } from '../store/gameStore';
import { HiLoCounter } from '../strategy/hiLoCounter';
import { calculateKellyBet, getBettingAdvice, RISK_PROFILES } from '../strategy/kellyCriterion';
import { getStrategyRecommendation, getConfidenceDescription, getCountStatusDescription } from '../strategy/strategyRecommendation';

/**
 * Strategy Panel Component
 * Displays Hi-Lo count, strategy recommendations, and betting advice
 */
export function StrategyPanel() {
  const strategyState = useGameStore((state) => state.strategyState);
  const currentHands = useGameStore((state) => state.currentHands);
  const dealerCards = useGameStore((state) => state.dealerCards);

  // Create counter from stored state
  const counter = useMemo(() => {
    const c = new HiLoCounter(8);
    if (strategyState.cardsSeen > 0) {
      c.setState({
        runningCount: strategyState.runningCount,
        cardsSeen: strategyState.cardsSeen,
        decksRemaining: strategyState.decksRemaining,
        trueCount: strategyState.trueCount,
      });
    }
    return c;
  }, [strategyState]);

  // Get current hand
  const currentHand = currentHands?.[0];
  const dealerCard = dealerCards?.[0];

  // Get strategy recommendation
  const recommendation = useMemo(() => {
    if (!currentHand || !dealerCard) return null;
    return getStrategyRecommendation(
      currentHand.cards,
      currentHand.total || 0,
      dealerCard,
      strategyState.trueCount
    );
  }, [currentHand, dealerCard, strategyState.trueCount]);

  // Get betting recommendation
  const bettingRec = useMemo(() => {
    // Map kellyFraction to risk profile
    let riskProfile = RISK_PROFILES.conservative;
    if (strategyState.kellyFraction >= 0.4) {
      riskProfile = RISK_PROFILES.aggressive;
    } else if (strategyState.kellyFraction <= 0.15) {
      riskProfile = RISK_PROFILES.defensive;
    }
    
    return calculateKellyBet(
      strategyState.bankroll,
      strategyState.trueCount,
      50, // base unit
      riskProfile
    );
  }, [strategyState]);

  const countStatus = getCountStatusDescription(strategyState.trueCount);
  const countColor =
    strategyState.trueCount > 0
      ? 'text-green-600'
      : strategyState.trueCount < 0
        ? 'text-red-600'
        : 'text-gray-600';

  return (
    <div className="bg-white rounded-lg shadow-lg p-6 max-w-md">
      <h2 className="text-2xl font-bold mb-6">Strategy Guide</h2>

      {/* Card Count Section */}
      <div className="mb-6 pb-6 border-b">
        <h3 className="text-lg font-semibold mb-3">Card Count</h3>
        <div className="grid grid-cols-2 gap-4">
          <div>
            <p className="text-sm text-gray-600">Running Count</p>
            <p className={`text-2xl font-bold ${countColor}`}>{strategyState.runningCount}</p>
          </div>
          <div>
            <p className="text-sm text-gray-600">True Count</p>
            <p className={`text-2xl font-bold ${countColor}`}>{strategyState.trueCount.toFixed(2)}</p>
          </div>
          <div>
            <p className="text-sm text-gray-600">Cards Seen</p>
            <p className="text-lg font-semibold">{strategyState.cardsSeen}</p>
          </div>
          <div>
            <p className="text-sm text-gray-600">Decks Left</p>
            <p className="text-lg font-semibold">{strategyState.decksRemaining.toFixed(1)}</p>
          </div>
        </div>
        <div className="mt-3 p-2 bg-blue-50 rounded">
          <p className="text-sm font-semibold">
            Status: <span className={countColor}>{countStatus}</span>
          </p>
        </div>
      </div>

      {/* Strategy Recommendation Section */}
      {recommendation && (
        <div className="mb-6 pb-6 border-b">
          <h3 className="text-lg font-semibold mb-3">Recommended Action</h3>
          <div className="bg-blue-50 p-4 rounded-lg mb-3">
            <p className="text-2xl font-bold text-blue-600 uppercase">{recommendation.action}</p>
            <p className="text-sm text-gray-600 mt-1">{recommendation.explanation}</p>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <p className="text-xs text-gray-600">Confidence</p>
              <p className="font-semibold">{getConfidenceDescription(recommendation.confidence)}</p>
            </div>
            <div>
              <p className="text-xs text-gray-600">Expected Value</p>
              <p className={`font-semibold ${recommendation.expectedValue > 0 ? 'text-green-600' : 'text-red-600'}`}>
                {recommendation.expectedValue > 0 ? '+' : ''}
                {(recommendation.expectedValue * 100).toFixed(1)}%
              </p>
            </div>
          </div>
          {recommendation.countAdjustment !== 'No adjustment' && (
            <div className="mt-3 p-2 bg-yellow-50 rounded">
              <p className="text-xs text-yellow-800">{recommendation.countAdjustment}</p>
            </div>
          )}
          {recommendation.insuranceRecommendation === 'insurance' && (
            <div className="mt-3 p-3 bg-orange-50 rounded border border-orange-200">
              <p className="text-sm font-semibold text-orange-800">💡 Insurance Available</p>
              <p className="text-xs text-orange-700 mt-1">
                High count detected. Consider taking insurance on this hand.
              </p>
            </div>
          )}
        </div>
      )}

      {/* Betting Recommendation Section */}
      <div className="mb-6">
        <h3 className="text-lg font-semibold mb-3">Betting Advice</h3>
        <div className="bg-green-50 p-4 rounded-lg mb-3">
          <p className="text-sm text-gray-600">Recommended Bet</p>
          <p className="text-3xl font-bold text-green-600">${bettingRec.recommendedBet}</p>
          <p className="text-xs text-gray-600 mt-1">Base Unit: ${bettingRec.baseUnit}</p>
        </div>
        <div className="grid grid-cols-2 gap-3">
          <div>
            <p className="text-xs text-gray-600">Win Probability</p>
            <p className="font-semibold">{(bettingRec.winProbability * 100).toFixed(1)}%</p>
          </div>
          <div>
            <p className="text-xs text-gray-600">Kelly Fraction</p>
            <p className="font-semibold">{(bettingRec.kellyFraction * 100).toFixed(1)}%</p>
          </div>
        </div>
        <div className="mt-3 p-2 bg-blue-50 rounded">
          <p className="text-xs text-blue-800">{getBettingAdvice(strategyState.trueCount)}</p>
        </div>
      </div>

      {/* Info Footer */}
      <div className="text-xs text-gray-500 text-center">
        <p>Strategy based on Hi-Lo counting system</p>
        <p>Use for educational purposes only</p>
      </div>
    </div>
  );
}
