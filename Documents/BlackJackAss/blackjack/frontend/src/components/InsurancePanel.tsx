// InsurancePanel.tsx - Insurance offer modal component
import React, { useState } from 'react';
import './InsurancePanel.css';

interface InsurancePanelProps {
  handId: string;
  dealerUpcard: string;
  originalBet: number;
  playerBalance: number;
  onAccept: (insuranceAmount: number) => Promise<void>;
  onDecline: () => Promise<void>;
  isLoading?: boolean;
}

export const InsurancePanel: React.FC<InsurancePanelProps> = ({
  handId,
  dealerUpcard,
  originalBet,
  playerBalance,
  onAccept,
  onDecline,
  isLoading = false
}) => {
  const [selectedAmount, setSelectedAmount] = useState<number>(originalBet * 0.5);
  const [isProcessing, setIsProcessing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const maxInsuranceAmount = originalBet * 0.5;
  const payout = selectedAmount * 2; // 2:1 odds

  const handleAccept = async () => {
    if (selectedAmount <= 0) {
      setError('Insurance amount must be greater than 0');
      return;
    }

    if (selectedAmount > playerBalance) {
      setError('Insufficient balance for this insurance amount');
      return;
    }

    setIsProcessing(true);
    setError(null);

    try {
      await onAccept(selectedAmount);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to accept insurance');
      setIsProcessing(false);
    }
  };

  const handleDecline = async () => {
    setIsProcessing(true);
    setError(null);

    try {
      await onDecline();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to decline insurance');
      setIsProcessing(false);
    }
  };

  return (
    <div className="insurance-panel-overlay">
      <div className="insurance-panel">
        <div className="insurance-header">
          <h3>Insurance Offer</h3>
          <p className="dealer-info">Dealer shows {dealerUpcard}</p>
        </div>

        <div className="insurance-content">
          {/* Offer Details */}
          <div className="offer-details">
            <div className="detail-row">
              <label>Original Bet:</label>
              <span className="value">${originalBet.toFixed(2)}</span>
            </div>
            <div className="detail-row">
              <label>Max Insurance (50%):</label>
              <span className="value">${maxInsuranceAmount.toFixed(2)}</span>
            </div>
            <div className="detail-row">
              <label>Your Balance:</label>
              <span className={`value ${playerBalance < selectedAmount ? 'insufficient' : ''}`}>
                ${playerBalance.toFixed(2)}
              </span>
            </div>
          </div>

          {/* Insurance Amount Selector */}
          <div className="amount-selector">
            <label htmlFor="insurance-amount">Insurance Amount:</label>
            <div className="amount-input-group">
              <input
                id="insurance-amount"
                type="range"
                min="0"
                max={maxInsuranceAmount}
                step="0.50"
                value={selectedAmount}
                onChange={(e) => setSelectedAmount(parseFloat(e.target.value))}
                disabled={isProcessing || isLoading}
                className="amount-slider"
              />
              <input
                type="number"
                min="0"
                max={maxInsuranceAmount}
                step="0.50"
                value={selectedAmount}
                onChange={(e) => {
                  const val = parseFloat(e.target.value);
                  if (!isNaN(val) && val >= 0 && val <= maxInsuranceAmount) {
                    setSelectedAmount(val);
                  }
                }}
                disabled={isProcessing || isLoading}
                className="amount-input"
              />
            </div>
          </div>

          {/* Payout Explanation */}
          <div className="payout-info">
            <div className="payout-row">
              <span>Insurance Amount:</span>
              <span className="amount">${selectedAmount.toFixed(2)}</span>
            </div>
            <div className="payout-row highlight">
              <span>Payout if Dealer BJ (2:1):</span>
              <span className="amount">${payout.toFixed(2)}</span>
            </div>
            <div className="payout-explanation">
              💡 If dealer has blackjack, you win ${payout.toFixed(2)}. If not, you lose ${selectedAmount.toFixed(2)}.
            </div>
          </div>

          {/* Error Display */}
          {error && (
            <div className="error-message">
              ⚠️ {error}
            </div>
          )}
        </div>

        {/* Action Buttons */}
        <div className="insurance-actions">
          <button
            className="btn btn-decline"
            onClick={handleDecline}
            disabled={isProcessing || isLoading}
          >
            Decline Insurance
          </button>
          <button
            className="btn btn-accept"
            onClick={handleAccept}
            disabled={isProcessing || isLoading || selectedAmount <= 0}
          >
            {isProcessing ? 'Processing...' : 'Accept Insurance'}
          </button>
        </div>
      </div>
    </div>
  );
};
