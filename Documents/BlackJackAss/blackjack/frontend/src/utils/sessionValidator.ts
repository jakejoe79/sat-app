import { GameSession } from '../types/session.types';
import { validateFullSession, validateTimestamp, validateBankroll } from './sessionCrypto';

/**
 * Session validation utilities
 * Validates session integrity, expiration, and state consistency
 */

/**
 * Validate hand state consistency
 */
export function validateHandState(gameState: GameSession['gameState']): boolean {
  // Check that hands have valid structure
  if (!Array.isArray(gameState.playerHands)) {
    console.warn('Invalid player hands structure');
    return false;
  }

  // Check that current hand index is within bounds
  if (gameState.currentHandIndex < 0 || gameState.currentHandIndex >= gameState.playerHands.length) {
    if (gameState.playerHands.length > 0) {
      console.warn('Current hand index out of bounds');
      return false;
    }
  }

  // Check that dealer hand has valid structure
  if (!gameState.dealerHand || !Array.isArray(gameState.dealerHand.cards)) {
    console.warn('Invalid dealer hand structure');
    return false;
  }

  // Check that deck has valid structure
  if (!Array.isArray(gameState.deck)) {
    console.warn('Invalid deck structure');
    return false;
  }

  return true;
}

/**
 * Validate strategy state consistency
 */
export function validateStrategyState(strategyState: GameSession['strategyState']): boolean {
  // Check running count is a number
  if (typeof strategyState.runningCount !== 'number') {
    console.warn('Invalid running count');
    return false;
  }

  // Check cards seen is non-negative
  if (strategyState.cardsSeen < 0) {
    console.warn('Cards seen cannot be negative');
    return false;
  }

  // Check Kelly fraction is between 0 and 1
  if (strategyState.kellyFraction <= 0 || strategyState.kellyFraction > 1) {
    console.warn('Kelly fraction must be between 0 and 1');
    return false;
  }

  // Check decks remaining is positive
  if (strategyState.decksRemaining <= 0) {
    console.warn('Decks remaining must be positive');
    return false;
  }

  return true;
}

/**
 * Comprehensive session validation
 */
export function validateRestoredSession(session: GameSession): {
  valid: boolean;
  reason?: string;
} {
  // Check checksum and timestamp
  if (!validateFullSession(session)) {
    return { valid: false, reason: 'Session checksum or timestamp validation failed' };
  }

  // Check bankroll
  if (!validateBankroll(session.strategyState.bankroll)) {
    return { valid: false, reason: 'Session bankroll out of valid range' };
  }

  // Check hand state
  if (!validateHandState(session.gameState)) {
    return { valid: false, reason: 'Session hand state is invalid' };
  }

  // Check strategy state
  if (!validateStrategyState(session.strategyState)) {
    return { valid: false, reason: 'Session strategy state is invalid' };
  }

  return { valid: true };
}

/**
 * Validate session before restoration
 * Returns detailed validation result
 */
export function validateSessionForRestoration(session: unknown): {
  valid: boolean;
  errors: string[];
} {
  const errors: string[] = [];

  // Type check
  if (!session || typeof session !== 'object') {
    errors.push('Session is not a valid object');
    return { valid: false, errors };
  }

  const s = session as any;

  // Check required fields
  if (!s.sessionId || typeof s.sessionId !== 'string') {
    errors.push('Missing or invalid sessionId');
  }

  if (!s.timestamp || typeof s.timestamp !== 'number') {
    errors.push('Missing or invalid timestamp');
  }

  if (!s.gameState || typeof s.gameState !== 'object') {
    errors.push('Missing or invalid gameState');
  }

  if (!s.strategyState || typeof s.strategyState !== 'object') {
    errors.push('Missing or invalid strategyState');
  }

  if (!s.checksum || typeof s.checksum !== 'string') {
    errors.push('Missing or invalid checksum');
  }

  if (errors.length > 0) {
    return { valid: false, errors };
  }

  // Detailed validation
  const result = validateRestoredSession(s as GameSession);
  if (!result.valid) {
    errors.push(result.reason || 'Session validation failed');
  }

  return {
    valid: errors.length === 0,
    errors,
  };
}
