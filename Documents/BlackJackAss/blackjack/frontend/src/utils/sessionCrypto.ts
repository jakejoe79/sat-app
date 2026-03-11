import { GameSession } from '../types/session.types';

const SESSION_KEY = 'bj_session_key_v1';

/**
 * Encrypt session data using XOR (for demo; use AES-256 in production)
 */
export function encryptSession(session: Omit<GameSession, 'checksum'>): string {
  const data = JSON.stringify(session);
  const encrypted = btoa(
    data
      .split('')
      .map((c, i) =>
        String.fromCharCode(c.charCodeAt(0) ^ SESSION_KEY.charCodeAt(i % SESSION_KEY.length))
      )
      .join('')
  );
  return encrypted;
}

/**
 * Decrypt session data using XOR
 */
export function decryptSession(encrypted: string): GameSession | null {
  try {
    const decrypted = atob(encrypted)
      .split('')
      .map((c, i) =>
        String.fromCharCode(c.charCodeAt(0) ^ SESSION_KEY.charCodeAt(i % SESSION_KEY.length))
      )
      .join('');
    return JSON.parse(decrypted);
  } catch {
    return null;
  }
}

/**
 * Generate checksum for session validation
 */
export function generateChecksum(session: Omit<GameSession, 'checksum'>): string {
  const data = JSON.stringify(session);
  let hash = 0;
  for (let i = 0; i < data.length; i++) {
    const char = data.charCodeAt(i);
    hash = (hash << 5) - hash + char;
    hash = hash & hash; // Convert to 32bit integer
  }
  return hash.toString(16);
}

/**
 * Validate session checksum
 */
export function validateSession(session: GameSession): boolean {
  const { checksum, ...data } = session;
  return generateChecksum(data) === checksum;
}

/**
 * Validate session timestamp (reject if > 24 hours old)
 */
export function validateTimestamp(timestamp: number): boolean {
  const now = Date.now();
  const age = now - timestamp;
  const maxAge = 24 * 60 * 60 * 1000; // 24 hours
  return age <= maxAge;
}

/**
 * Validate session bankroll (must be between 0 and 1,000,000)
 */
export function validateBankroll(bankroll: number): boolean {
  return bankroll >= 0 && bankroll <= 1_000_000;
}

/**
 * Full session validation
 */
export function validateFullSession(session: GameSession): boolean {
  // Check checksum
  if (!validateSession(session)) {
    console.warn('Session checksum validation failed');
    return false;
  }

  // Check timestamp
  if (!validateTimestamp(session.timestamp)) {
    console.warn('Session expired (> 24 hours old)');
    return false;
  }

  // Check bankroll
  if (!validateBankroll(session.strategyState.bankroll)) {
    console.warn('Session bankroll out of valid range');
    return false;
  }

  return true;
}
