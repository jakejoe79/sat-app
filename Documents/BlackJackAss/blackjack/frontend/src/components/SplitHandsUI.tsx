// SplitHandsUI.tsx - Component for displaying and managing split hands
import React, { useState } from 'react';
import { Card } from './Card';
import './SplitHandsUI.css';

interface Hand {
  id: number;
  cards: string[];
  bet: number;
  action?: 'hit' | 'stand' | 'split' | 'double' | 'surrender';
  result?: 'win' | 'loss' | 'push';
  payout?: number;
  total?: number | number[];
  advice?: string;
  splitAnalysis?: { ev: number; correct: boolean };
}

interface SplitHandsUIProps {
  hands: Hand[];
  activeHandIndex: number;
  onSplit: (handId: number) => Promise<void>;
  onHandAction: (handId: number, action: string) => Promise<void>;
  canSplit: (hand: Hand) => boolean;
  loading?: boolean;
  phase?: 'deal' | 'action' | 'resolve';
}

export const SplitHandsUI: React.FC<SplitHandsUIProps> = ({
  hands,
  activeHandIndex,
  onSplit,
  onHandAction,
  canSplit,
  loading = false,
  phase = 'action'
}) => {
  const [splitInProgress, setSplitInProgress] = useState(false);

  const handleSplit = async (handId: number) => {
    if (splitInProgress || loading) return;
    
    setSplitInProgress(true);
    try {
      await onSplit(handId);
    } finally {
      setSplitInProgress(false);
    }
  };

  const getHandTotal = (hand: Hand): string => {
    if (Array.isArray(hand.total)) {
      return hand.total.join(' / ');
    }
    return hand.total?.toString() || '?';
  };

  const isAceSplit = (hand: Hand): boolean => {
    return hand.cards.length === 1 && hand.cards[0] === 'A';
  };

  const canResplit = (hand: Hand): boolean => {
    // Cannot resplit Aces
    if (isAceSplit(hand)) {
      return false;
    }
    return canSplit(hand);
  };

  return (
    <div className="split-hands-container">
      {/* Hand Counter */}
      <div className="hand-counter">
        Hand {activeHandIndex + 1} of {hands.length}
      </div>

      {/* Split Hands Grid */}
      <div className="split-hands-grid">
        {hands.map((hand, index) => (
          <div
            key={hand.id}
            className={`split-hand-card ${
              index === activeHandIndex ? 'active' : ''
            } ${hand.result || ''} ${hand.action ? 'acted' : ''}`}
          >
            {/* Active Indicator */}
            {index === activeHandIndex && (
              <div className="active-indicator">
                <span className="active-badge">ACTIVE</span>
              </div>
            )}

            {/* Hand Header */}
            <div className="hand-header">
              <h4>Hand {index + 1}</h4>
              <div className="bet-amount">${hand.bet}</div>
            </div>

            {/* Cards */}
            <div className="hand-cards">
              {hand.cards.map((card, i) => (
                <Card key={i} value={card} />
              ))}
            </div>

            {/* Total */}
            <div className="hand-total">
              Total: {getHandTotal(hand)}
            </div>

            {/* Advice */}
            {hand.advice && (
              <div className="advice-bubble">
                💡 {hand.advice}
              </div>
            )}

            {/* Split Analysis */}
            {hand.splitAnalysis && (
              <div className={`split-badge ${hand.splitAnalysis.correct ? 'good' : 'bad'}`}>
                Split EV: {hand.splitAnalysis.ev.toFixed(2)}
                {hand.splitAnalysis.correct ? ' ✅' : ' ❌'}
              </div>
            )}

            {/* Action Buttons */}
            {phase === 'action' && index === activeHandIndex && !hand.action && (
              <div className="action-buttons">
                <button
                  className="action-btn hit-btn"
                  onClick={() => onHandAction(hand.id, 'hit')}
                  disabled={loading || splitInProgress}
                >
                  Hit
                </button>
                <button
                  className="action-btn stand-btn"
                  onClick={() => onHandAction(hand.id, 'stand')}
                  disabled={loading || splitInProgress}
                >
                  Stand
                </button>
                {canResplit(hand) && (
                  <button
                    className="action-btn split-btn"
                    onClick={() => handleSplit(hand.id)}
                    disabled={loading || splitInProgress}
                    title={isAceSplit(hand) ? 'Cannot resplit Aces' : 'Split this hand'}
                  >
                    Split
                  </button>
                )}
                <button
                  className="action-btn double-btn"
                  onClick={() => onHandAction(hand.id, 'double')}
                  disabled={loading || splitInProgress}
                >
                  Double
                </button>
              </div>
            )}

            {/* Result */}
            {hand.result && (
              <div className={`result-overlay ${hand.result}`}>
                <div className="result-text">{hand.result.toUpperCase()}</div>
                <div className="payout">
                  {hand.payout && hand.payout > hand.bet ? '+' : ''}
                  ${hand.payout || 0}
                </div>
              </div>
            )}
          </div>
        ))}
      </div>

      {/* Split in Progress Indicator */}
      {splitInProgress && (
        <div className="split-progress-overlay">
          <div className="spinner"></div>
          <p>Splitting hand...</p>
        </div>
      )}
    </div>
  );
};
