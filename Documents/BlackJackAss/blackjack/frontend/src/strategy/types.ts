/**
 * Strategy Types - Core interfaces for the strategy engine
 */

export type Action = 'hit' | 'stand' | 'double' | 'split' | 'surrender';

export interface Card {
  rank: string; // '2'-'10', 'J', 'Q', 'K', 'A'
  suit: string; // '♠', '♥', '♦', '♣'
}

export interface Hand {
  cards: Card[];
  hardTotal: number;
  softTotal?: number;
  isSoft: boolean;
  isPair: boolean;
}

export interface StrategyDecision {
  action: Action;
  confidence: number; // 0-1, for UI highlighting
  explanation: string;
  isDeviation: boolean; // True if this differs from basic strategy
}

export interface GameState {
  playerHand: Hand;
  dealerUpcard: Card;
  trueCount: number;
  rules: GameRules;
}

export interface GameRules {
  canSurrender: boolean;
  canDoubleAfterSplit: boolean;
  canResplit: boolean;
  dealerHitsOnSoft17: boolean;
  blackjackPayout: number; // 1.5 or 1.2
}

export interface CounterState {
  runningCount: number;
  trueCount: number;
  decksRemaining: number;
  cardsDealt: number;
}

export interface BettingConfig {
  minBet: number;
  maxBet: number;
  bankroll: number;
  kellyFraction: number; // 0.25 = quarter Kelly
  units: number; // max betting units
}

export interface IndexPlay {
  hand: string;
  dealerUpcard: string;
  index: number;
  action: Action;
  description: string;
}
