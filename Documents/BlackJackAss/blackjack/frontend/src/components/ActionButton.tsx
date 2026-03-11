// ActionButton.tsx - Game action buttons
import React from 'react';
import './ActionButton.css';

interface ActionButtonProps {
  action: 'hit' | 'stand' | 'split' | 'double' | 'surrender';
  onClick: () => void;
  disabled?: boolean;
  recommended?: boolean;  // Based on basic strategy
}

const actionConfig = {
  hit: { label: 'Hit', color: '#3b82f6', icon: '👇' },
  stand: { label: 'Stand', color: '#22c55e', icon: '✋' },
  split: { label: 'Split', color: '#a855f7', icon: '✂️' },
  double: { label: 'Double', color: '#f59e0b', icon: '2️⃣' },
  surrender: { label: 'Surrender', color: '#6b7280', icon: '🏳️' }
};

export const ActionButton: React.FC<ActionButtonProps> = ({
  action,
  onClick,
  disabled = false,
  recommended = false
}) => {
  const config = actionConfig[action];

  return (
    <button
      className={`action-btn ${action} ${recommended ? 'recommended' : ''} ${disabled ? 'disabled' : ''}`}
      onClick={onClick}
      disabled={disabled}
      style={{ '--btn-color': config.color } as React.CSSProperties}
    >
      <span className="icon">{config.icon}</span>
      <span className="label">{config.label}</span>
      {recommended && <span className="badge">✓ Best</span>}
    </button>
  );
};
