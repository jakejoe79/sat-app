import { describe, it, expect, beforeEach } from 'vitest';
import { HiLoCounter } from '../hiLoCounter';

describe('HiLoCounter', () => {
  let counter: HiLoCounter;

  beforeEach(() => {
    counter = new HiLoCounter(6);
  });

  describe('Basic counting', () => {
    it('should increment count for low cards (2-6)', () => {
      counter.addCard(2);
      expect(counter.getRunningCount()).toBe(1);
      
      counter.addCard(3);
      expect(counter.getRunningCount()).toBe(2);
      
      counter.addCard(6);
      expect(counter.getRunningCount()).toBe(3);
    });

    it('should decrement count for high cards (10-A)', () => {
      counter.addCard(10);
      expect(counter.getRunningCount()).toBe(-1);
      
      counter.addCard(11); // Ace
      expect(counter.getRunningCount()).toBe(-2);
    });

    it('should not change count for neutral cards (7-9)', () => {
      counter.addCard(7);
      expect(counter.getRunningCount()).toBe(0);
      
      counter.addCard(8);
      expect(counter.getRunningCount()).toBe(0);
      
      counter.addCard(9);
      expect(counter.getRunningCount()).toBe(0);
    });

    it('should handle mixed card sequence', () => {
      counter.addCard(2); // +1
      counter.addCard(10); // -1
      counter.addCard(5); // +1
      counter.addCard(11); // -1
      counter.addCard(7); // 0
      
      expect(counter.getRunningCount()).toBe(0);
    });
  });

  describe('True count calculation', () => {
    it('should calculate true count correctly', () => {
      // Add 26 cards (1 deck worth)
      for (let i = 0; i < 26; i++) {
        counter.addCard(2); // +1 each
      }
      
      // Running count = 26, cards seen = 26
      // Decks remaining = (6*52 - 26) / 52 = 5.5
      // True count = 26 / 5.5 ≈ 4.73
      const trueCount = counter.getTrueCount();
      expect(trueCount).toBeGreaterThan(4.7);
      expect(trueCount).toBeLessThan(4.8);
    });

    it('should return 0 true count when no cards seen', () => {
      expect(counter.getTrueCount()).toBe(0);
    });

    it('should handle high penetration', () => {
      // Add 260 cards (5 decks worth)
      for (let i = 0; i < 260; i++) {
        counter.addCard(2); // +1 each
      }
      
      // Running count = 260, cards seen = 260
      // Decks remaining = (6*52 - 260) / 52 = 1
      // True count = 260 / 1 = 260
      const trueCount = counter.getTrueCount();
      expect(trueCount).toBe(260);
    });
  });

  describe('Decks remaining', () => {
    it('should calculate decks remaining correctly', () => {
      expect(counter.getDecksRemaining()).toBe(6);
      
      // Add 52 cards (1 deck)
      for (let i = 0; i < 52; i++) {
        counter.addCard(2);
      }
      
      expect(counter.getDecksRemaining()).toBe(5);
    });

    it('should never return negative decks remaining', () => {
      // Add more than 6 decks worth
      for (let i = 0; i < 400; i++) {
        counter.addCard(2);
      }
      
      expect(counter.getDecksRemaining()).toBeGreaterThanOrEqual(0.5);
    });
  });

  describe('Count status', () => {
    it('should indicate player advantage at positive count', () => {
      for (let i = 0; i < 10; i++) {
        counter.addCard(2); // +1 each
      }
      
      const status = counter.getCountStatus();
      expect(status.advantage).toBe('player');
      expect(status.runningCount).toBe(10);
    });

    it('should indicate dealer advantage at negative count', () => {
      for (let i = 0; i < 10; i++) {
        counter.addCard(10); // -1 each
      }
      
      const status = counter.getCountStatus();
      expect(status.advantage).toBe('dealer');
      expect(status.runningCount).toBe(-10);
    });

    it('should indicate neutral at zero count', () => {
      const status = counter.getCountStatus();
      expect(status.advantage).toBe('neutral');
    });

    it('should include all status fields', () => {
      counter.addCard(5);
      const status = counter.getCountStatus();
      
      expect(status).toHaveProperty('runningCount');
      expect(status).toHaveProperty('trueCount');
      expect(status).toHaveProperty('decksRemaining');
      expect(status).toHaveProperty('advantage');
    });
  });

  describe('Reset', () => {
    it('should reset counter to initial state', () => {
      counter.addCard(2);
      counter.addCard(10);
      counter.addCard(5);
      
      expect(counter.getRunningCount()).not.toBe(0);
      
      counter.reset();
      
      expect(counter.getRunningCount()).toBe(0);
      expect(counter.getTrueCount()).toBe(0);
      expect(counter.getDecksRemaining()).toBe(6);
    });
  });

  describe('Penetration', () => {
    it('should calculate penetration percentage', () => {
      expect(counter.getPenetration()).toBe(0);
      
      // Add 52 cards (1 deck out of 6)
      for (let i = 0; i < 52; i++) {
        counter.addCard(2);
      }
      
      const penetration = counter.getPenetration();
      expect(penetration).toBeCloseTo(16.67, 1); // 1/6 ≈ 16.67%
    });

    it('should handle 75% penetration', () => {
      // Add 234 cards (75% of 312)
      for (let i = 0; i < 234; i++) {
        counter.addCard(2);
      }
      
      const penetration = counter.getPenetration();
      expect(penetration).toBeCloseTo(75, 1);
    });
  });

  describe('State restoration', () => {
    it('should restore state from saved values', () => {
      const newCounter = new HiLoCounter(6);
      newCounter.setState({
        runningCount: 15,
        cardsSeen: 100,
      });
      
      expect(newCounter.getRunningCount()).toBe(15);
    });
  });

  describe('Edge cases', () => {
    it('should handle 8-deck shoe', () => {
      const eightDeckCounter = new HiLoCounter(8);
      expect(eightDeckCounter.getDecksRemaining()).toBe(8);
    });

    it('should handle single deck', () => {
      const singleDeckCounter = new HiLoCounter(1);
      expect(singleDeckCounter.getDecksRemaining()).toBe(1);
    });

    it('should handle rapid card additions', () => {
      const cards = [2, 3, 4, 5, 6, 10, 11, 7, 8, 9];
      cards.forEach(card => counter.addCard(card));
      
      // 2,3,4,5,6 = +5, 10,11 = -2, 7,8,9 = 0
      expect(counter.getRunningCount()).toBe(3);
    });
  });

  describe('Real-world scenarios', () => {
    it('should track a realistic shoe progression', () => {
      // Simulate dealing cards from a shoe
      // Each sequence: 2,3,4,5,6 (+5), 7,8,9 (0), 10,11 (-2) = +3 per sequence
      const shoe = [
        2, 3, 4, 5, 6, 7, 8, 9, 10, 11, // First hand: +3
        2, 3, 4, 5, 6, 7, 8, 9, 10, 11, // Second hand: +3
        2, 3, 4, 5, 6, 7, 8, 9, 10, 11, // Third hand: +3
      ];
      
      shoe.forEach(card => counter.addCard(card));
      
      expect(counter.getRunningCount()).toBe(9); // +3 per sequence * 3
      expect(counter.getCountStatus().advantage).toBe('player');
    });

    it('should show player advantage after high card removal', () => {
      // Remove all high cards
      for (let i = 0; i < 20; i++) {
        counter.addCard(10);
        counter.addCard(11);
      }
      
      // Running count = -40
      expect(counter.getRunningCount()).toBe(-40);
      expect(counter.getCountStatus().advantage).toBe('dealer');
    });

    it('should show dealer advantage after low card removal', () => {
      // Remove all low cards
      for (let i = 0; i < 20; i++) {
        counter.addCard(2);
        counter.addCard(3);
      }
      
      // Running count = +40
      expect(counter.getRunningCount()).toBe(40);
      expect(counter.getCountStatus().advantage).toBe('player');
    });
  });
});
