// Card.tsx - Reusable playing card component
import React from 'react';
import './Card.css';

interface CardProps {
  value: string;  // "A", "2"-"10", "J", "Q", "K"
  suit?: string;  // "♠", "♥", "♦", "♣" (optional for now)
  hidden?: boolean;  // For dealer hole card
}

export const Card: React.FC<CardProps> = ({ value, suit = "♠", hidden = false }) => {
  const isRed = suit === "♥" || suit === "♦";

  if (hidden) {
    return (
      <div className="card hidden">
        <div className="card-back">🂠</div>
      </div>
    );
  }

  return (
    <div className={`card ${isRed ? 'red' : 'black'}`}>
      <div className="card-corner top">
        <span className="value">{value}</span>
        <span className="suit">{suit}</span>
      </div>
      <div className="card-center">{suit}</div>
      <div className="card-corner bottom">
        <span className="value">{value}</span>
        <span className="suit">{suit}</span>
      </div>
    </div>
  );
};
