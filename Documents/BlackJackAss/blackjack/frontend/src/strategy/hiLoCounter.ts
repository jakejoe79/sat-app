/**
 * Hi-Lo Card Counter
 * Implements the Hi-Lo counting system for blackjack
 * - Low cards (2-6): +1
 * - Neutral cards (7-9): 0
 * - High cards (10-A): -1
 */

export interface CountStatus {
  runningCount: number;
  trueCount: number;
  decksRemaining: number;
  advantage: 'player' | 'dealer' | 'neutral';
}

export class HiLoCounter {
  private runningCount: number = 0;
  private cardsSeen: number = 0;
  private totalDecks: number = 6; // Standard shoe

  constructor(totalDecks: number = 6) {
    this.totalDecks = totalDecks;
  }

  /**
   * Set state from stored values (for restoration)
   */
  setState(state: { runningCount: number; cardsSeen: number; decksRemaining?: number; trueCount?: number }): void {
    this.runningCount = state.runningCount;
    this.cardsSeen = state.cardsSeen;
  }

  /**
   * Add a card to the count
   * @param rank Card rank (2-11, where 11 is Ace)
   */
  addCard(rank: number): void {
    if (rank >= 2 && rank <= 6) {
      this.runningCount++;
    } else if (rank >= 10 || rank === 1) {
      // 10, J, Q, K, A
      this.runningCount--;
    }
    // 7, 8, 9 don't affect count
    this.cardsSeen++;
  }

  /**
   * Get current running count
   */
  getRunningCount(): number {
    return this.runningCount;
  }

  /**
   * Calculate true count (running count / decks remaining)
   */
  getTrueCount(): number {
    const decksRemaining = this.getDecksRemaining();
    if (decksRemaining <= 0) return 0;
    return this.runningCount / decksRemaining;
  }

  /**
   * Get estimated decks remaining
   */
  getDecksRemaining(): number {
    const cardsRemaining = this.totalDecks * 52 - this.cardsSeen;
    return Math.max(0.5, cardsRemaining / 52);
  }

  /**
   * Get count status with advantage indicator
   */
  getCountStatus(): CountStatus {
    const trueCount = this.getTrueCount();
    let advantage: 'player' | 'dealer' | 'neutral' = 'neutral';

    if (trueCount > 1) {
      advantage = 'player';
    } else if (trueCount < -1) {
      advantage = 'dealer';
    }

    return {
      runningCount: this.runningCount,
      trueCount,
      decksRemaining: this.getDecksRemaining(),
      advantage,
    };
  }

  /**
   * Reset counter for new shoe
   */
  reset(): void {
    this.runningCount = 0;
    this.cardsSeen = 0;
  }

  /**
   * Get penetration percentage (cards dealt / total cards)
   */
  getPenetration(): number {
    return (this.cardsSeen / (this.totalDecks * 52)) * 100;
  }
}
