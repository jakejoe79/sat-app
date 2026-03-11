// SurrenderButton.tsx - Surrender action button component
import React, { useState } from 'react';
import './SurrenderButton.css';

interface SurrenderButtonProps {
  handId: string;
  originalBet: number;
  isVisible: boolean;
  isDisabled: boolean;
  onSurrender: () => Promise<void>;
  isLoading?: boolean;
}

export const SurrenderButton: React.FC<SurrenderButtonProps> = ({
  handId,
  originalBet,
  isVisible,
  isDisabled,
  onSurrender,
  isLoading = false
}) => {
  const [isProcessing, setIsProcessing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [showConfirmation, setShowConfirmation] = useState(false);

  const refundAmount = originalBet * 0.5;

  const handleClick = () => {
    setShowConfirmation(true);
    setError(null);
  };

  const handleConfirm = async () => {
    setIsProcessing(true);
    setError(null);

    try {
      await onSurrender();
      setShowConfirmation(false);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to surrender');
      setIsProcessing(false);
    }
  };

  const handleCancel = () => {
    setShowConfirmation(false);
    setError(null);
  };

  if (!isVisible) {
    return null;
  }

  return (
    <>
      <button
        className="surrender-button"
        onClick={handleClick}
        disabled={isDisabled || isLoading || isProcessing}
        title={isDisabled ? 'Surrender only available on first action' : 'Surrender this hand and recover 50% of bet'}
        aria-label="Surrender hand"
      >
        <span className="surrender-icon">🏳️</span>
        <span className="surrender-text">Surrender</span>
      </button>

      {showConfirmation && (
        <div className="surrender-confirmation-overlay">
          <div className="surrender-confirmation">
            <div className="confirmation-header">
              <h4>Confirm Surrender</h4>
            </div>

            <div className="confirmation-content">
              <p className="confirmation-message">
                Are you sure you want to surrender this hand?
              </p>

              <div className="surrender-details">
                <div className="detail-row">
                  <span>Original Bet:</span>
                  <span className="amount">${originalBet.toFixed(2)}</span>
                </div>
                <div className="detail-row highlight">
                  <span>You will receive (50%):</span>
                  <span className="amount">${refundAmount.toFixed(2)}</span>
                </div>
              </div>

              {error && (
                <div className="error-message">
                  ⚠️ {error}
                </div>
              )}
            </div>

            <div className="confirmation-actions">
              <button
                className="btn btn-cancel"
                onClick={handleCancel}
                disabled={isProcessing}
              >
                Keep Playing
              </button>
              <button
                className="btn btn-confirm"
                onClick={handleConfirm}
                disabled={isProcessing}
              >
                {isProcessing ? 'Surrendering...' : 'Confirm Surrender'}
              </button>
            </div>
          </div>
        </div>
      )}
    </>
  );
};
