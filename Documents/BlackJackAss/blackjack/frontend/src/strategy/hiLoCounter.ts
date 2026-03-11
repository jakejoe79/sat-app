/**
 * Hi-Lo Card Counter
 * Implements the Hi-Lo card counting system for blackjack
 * 
 * Card values:
 * 2-6: +1 (low cards favor player)
 * 7-9: 0 (neutral)
 * 10-A: -1 (high cards favor dealer)
 */

export interface CounterState {
  runningCount: number;
  cardsSeen: number;
  decksRemaining: number;
  trueCount: number;
}

export class HiLoCounter {
  private runningCount: number = 0;
  private cardsSeen: number = 0;
  private totalDecks: number = 8;
  private cardsPerDeck: number = 52;

  constructor(totalDecks: number = 8) {
    this.totalDecks = totalDecks;
  }

  /**
   * Get Hi-Lo value for a card
   * Returns +1 for 2-6, 0 for 7-9, -1 for 10-A
   */
  private getCardValue(rank: string): number {
    const r = rank.toUpperCase();
    if (['2', '3', '4', '5', '6'].includes(r)) return 1;
    if (['7', '8', '9'].includes(r)) return 0;
    if (['10', 'J', 'Q', 'K', 'A'].includes(r)) return -1;
    return 0;
  }

  /**
   * Add a card to the count
   */
  addCard(rank: string): void {
    const value = this.getCardValue(rank);
    this.runningCount += value;
    this.cardsSeen += 1;
  }

  /**
   * Add multiple cards at once
   */
  addCards(ranks: string[]): void {
    ranks.forEach((rank) => this.addCard(rank));
  }

  /**
   * Get current running count
   */
  getRunningCount(): number {
    return this.runningCount;
  }

  /**
   * Get number of cards seen
   */
  getCardsSeen(): number {
    return this.cardsSeen;
  }

  /**
   * Calculate decks remaining
   */
  getDecksRemaining(): number {
    const cardsRemaining = this.totalDecks * this.cardsPerDeck - this.cardsSeen;
    return Math.max(0.5, cardsRemaining / this.cardsPerDeck);
  }

  /**
   * Calculate true count (running count / decks remaining)
   * True count is more accurate than running count for betting decisions
   */
  getTrueCount(): number {
    const decksRemaining = this.getDecksRemaining();
    if (decksRemaining <= 0) return 0;
    return Math.round((this.runningCount / decksRemaining) * 100) / 100;
  }

  /**
   * Get count status indicator
   * Returns: 'player' (positive), 'neutral' (near 0), or 'dealer' (negative)
   */
  getCountStatus(): 'player' | 'neutral' | 'dealer' {
    const trueCount = this.getTrueCount();
    if (trueCount > 0.5) return 'player';
    if (trueCount < -0.5) return 'dealer';
    return 'neutral';
  }

  /**
   * Get player advantage percentage based on true count
   * Approximation: each +1 true count ≈ +0.5% player advantage
   */
  getPlayerAdvantage(): number {
    const trueCount = this.getTrueCount();
    return trueCount * 0.5;
  }

  /**
   * Reset counter for new shoe
   */
  reset(): void {
    this.runningCount = 0;
    this.cardsSeen = 0;
  }

  /**
   * Get full counter state
   */
  getState(): CounterState {
    return {
      runningCount: this.runningCount,
      cardsSeen: this.cardsSeen,
      decksRemaining: this.getDecksRemaining(),
      trueCount: this.getTrueCount(),
    };
  }

  /**
   * Restore counter from saved state
   */
  setState(state: CounterState): void {
    this.runningCount = state.runningCount;
    this.cardsSeen = state.cardsSeen;
  }

  /**
   * Get penetration percentage (cards dealt / total cards)
   */
  getPenetration(): number {
    const totalCards = this.totalDecks * this.cardsPerDeck;
    return (this.cardsSeen / totalCards) * 100;
  }

  /**
   * Check if shoe should be reshuffled (typically at 75% penetration)
   */
  shouldReshuffle(penetrationThreshold: number = 75): boolean {
    return this.getPenetration() >= penetrationThreshold;
  }
}

/**
 * Create a Hi-Lo counter instance
 */
export function createHiLoCounter(totalDecks: number = 8): HiLoCounter {
  return new HiLoCounter(totalDecks);
}
