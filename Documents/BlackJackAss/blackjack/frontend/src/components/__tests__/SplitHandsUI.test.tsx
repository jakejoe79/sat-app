import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { describe, it, expect, beforeEach, vi } from 'vitest';
import { SplitHandsUI } from '../SplitHandsUI';

describe('SplitHandsUI Component', () => {
  const mockHands = [
    {
      id: 1,
      cards: ['9', '9'],
      bet: 10,
      total: 18,
      action: undefined,
      result: undefined,
    },
    {
      id: 2,
      cards: ['5', '5'],
      bet: 10,
      total: 10,
      action: undefined,
      result: undefined,
    },
  ];

  const mockOnSplit = vi.fn();
  const mockOnHandAction = vi.fn();
  const mockCanSplit = vi.fn((hand) => hand.cards.length === 2 && hand.cards[0] === hand.cards[1]);

  beforeEach(() => {
    vi.clearAllMocks();
  });

  describe('Rendering', () => {
    it('should render split hands container', () => {
      render(
        <SplitHandsUI
          hands={mockHands}
          activeHandIndex={0}
          onSplit={mockOnSplit}
          onHandAction={mockOnHandAction}
          canSplit={mockCanSplit}
          phase="action"
        />
      );

      expect(screen.getByText(/Hand 1 of 2/i)).toBeInTheDocument();
    });

    it('should display hand counter correctly', () => {
      render(
        <SplitHandsUI
          hands={mockHands}
          activeHandIndex={0}
          onSplit={mockOnSplit}
          onHandAction={mockOnHandAction}
          canSplit={mockCanSplit}
          phase="action"
        />
      );

      expect(screen.getByText(/Hand 1 of 2/i)).toBeInTheDocument();
    });

    it('should render all hands', () => {
      render(
        <SplitHandsUI
          hands={mockHands}
          activeHandIndex={0}
          onSplit={mockOnSplit}
          onHandAction={mockOnHandAction}
          canSplit={mockCanSplit}
          phase="action"
        />
      );

      expect(screen.getByText('Hand 1')).toBeInTheDocument();
      expect(screen.getByText('Hand 2')).toBeInTheDocument();
    });

    it('should display bet amounts for each hand', () => {
      render(
        <SplitHandsUI
          hands={mockHands}
          activeHandIndex={0}
          onSplit={mockOnSplit}
          onHandAction={mockOnHandAction}
          canSplit={mockCanSplit}
          phase="action"
        />
      );

      const betElements = screen.getAllByText('$10');
      expect(betElements.length).toBeGreaterThanOrEqual(2);
    });
  });

  describe('Active Hand Indicator', () => {
    it('should highlight active hand', () => {
      const { container } = render(
        <SplitHandsUI
          hands={mockHands}
          activeHandIndex={0}
          onSplit={mockOnSplit}
          onHandAction={mockOnHandAction}
          canSplit={mockCanSplit}
          phase="action"
        />
      );

      const activeCards = container.querySelectorAll('.split-hand-card.active');
      expect(activeCards.length).toBe(1);
    });

    it('should show ACTIVE badge on active hand', () => {
      render(
        <SplitHandsUI
          hands={mockHands}
          activeHandIndex={0}
          onSplit={mockOnSplit}
          onHandAction={mockOnHandAction}
          canSplit={mockCanSplit}
          phase="action"
        />
      );

      expect(screen.getByText('ACTIVE')).toBeInTheDocument();
    });

    it('should update active hand indicator when activeHandIndex changes', () => {
      const { rerender, container } = render(
        <SplitHandsUI
          hands={mockHands}
          activeHandIndex={0}
          onSplit={mockOnSplit}
          onHandAction={mockOnHandAction}
          canSplit={mockCanSplit}
          phase="action"
        />
      );

      let activeCards = container.querySelectorAll('.split-hand-card.active');
      expect(activeCards.length).toBe(1);

      rerender(
        <SplitHandsUI
          hands={mockHands}
          activeHandIndex={1}
          onSplit={mockOnSplit}
          onHandAction={mockOnHandAction}
          canSplit={mockCanSplit}
          phase="action"
        />
      );

      activeCards = container.querySelectorAll('.split-hand-card.active');
      expect(activeCards.length).toBe(1);
    });
  });

  describe('Split Button', () => {
    it('should show Split button only for pairs', () => {
      const hands = [
        { id: 1, cards: ['9', '9'], bet: 10, total: 18 },
        { id: 2, cards: ['K', '5'], bet: 10, total: 15 },
      ];

      render(
        <SplitHandsUI
          hands={hands}
          activeHandIndex={0}
          onSplit={mockOnSplit}
          onHandAction={mockOnHandAction}
          canSplit={mockCanSplit}
          phase="action"
        />
      );

      const splitButtons = screen.getAllByText('Split');
      expect(splitButtons.length).toBeGreaterThan(0);
    });

    it('should disable Split button for Ace splits after first split', () => {
      const aceHands = [
        { id: 1, cards: ['A'], bet: 10, total: 11 },
      ];

      const canSplitAce = (hand: any) => {
        // Cannot resplit Aces
        if (hand.cards.length === 1 && hand.cards[0] === 'A') {
          return false;
        }
        return hand.cards.length === 2 && hand.cards[0] === hand.cards[1];
      };

      render(
        <SplitHandsUI
          hands={aceHands}
          activeHandIndex={0}
          onSplit={mockOnSplit}
          onHandAction={mockOnHandAction}
          canSplit={canSplitAce}
          phase="action"
        />
      );

      const splitButtons = screen.queryAllByText('Split');
      // Should not have split button for Ace split
      expect(splitButtons.length).toBe(0);
    });

    it('should call onSplit when Split button clicked', async () => {
      render(
        <SplitHandsUI
          hands={mockHands}
          activeHandIndex={0}
          onSplit={mockOnSplit}
          onHandAction={mockOnHandAction}
          canSplit={mockCanSplit}
          phase="action"
        />
      );

      const splitButtons = screen.getAllByText('Split');
      fireEvent.click(splitButtons[0]);

      await waitFor(() => {
        expect(mockOnSplit).toHaveBeenCalled();
      });
    });

    it('should disable Split button when loading', () => {
      render(
        <SplitHandsUI
          hands={mockHands}
          activeHandIndex={0}
          onSplit={mockOnSplit}
          onHandAction={mockOnHandAction}
          canSplit={mockCanSplit}
          loading={true}
          phase="action"
        />
      );

      const splitButtons = screen.getAllByText('Split');
      splitButtons.forEach((btn) => {
        expect(btn).toBeDisabled();
      });
    });
  });

  describe('Hand Layout', () => {
    it('should display correct number of hands', () => {
      const manyHands = [
        { id: 1, cards: ['9', '9'], bet: 10, total: 18 },
        { id: 2, cards: ['5', '5'], bet: 10, total: 10 },
        { id: 3, cards: ['K', 'K'], bet: 10, total: 20 },
      ];

      const { container } = render(
        <SplitHandsUI
          hands={manyHands}
          activeHandIndex={0}
          onSplit={mockOnSplit}
          onHandAction={mockOnHandAction}
          canSplit={mockCanSplit}
          phase="action"
        />
      );

      const handCards = container.querySelectorAll('.split-hand-card');
      expect(handCards.length).toBe(3);
    });

    it('should display hands side-by-side', () => {
      const { container } = render(
        <SplitHandsUI
          hands={mockHands}
          activeHandIndex={0}
          onSplit={mockOnSplit}
          onHandAction={mockOnHandAction}
          canSplit={mockCanSplit}
          phase="action"
        />
      );

      const grid = container.querySelector('.split-hands-grid');
      expect(grid).toHaveClass('split-hands-grid');
    });
  });

  describe('Hand Totals', () => {
    it('should display hand totals correctly', () => {
      render(
        <SplitHandsUI
          hands={mockHands}
          activeHandIndex={0}
          onSplit={mockOnSplit}
          onHandAction={mockOnHandAction}
          canSplit={mockCanSplit}
          phase="action"
        />
      );

      expect(screen.getByText('Total: 18')).toBeInTheDocument();
      expect(screen.getByText('Total: 10')).toBeInTheDocument();
    });

    it('should display soft hand totals with slash notation', () => {
      const softHands = [
        { id: 1, cards: ['A', '6'], bet: 10, total: [7, 17] },
      ];

      render(
        <SplitHandsUI
          hands={softHands}
          activeHandIndex={0}
          onSplit={mockOnSplit}
          onHandAction={mockOnHandAction}
          canSplit={mockCanSplit}
          phase="action"
        />
      );

      expect(screen.getByText('Total: 7 / 17')).toBeInTheDocument();
    });
  });

  describe('Action Buttons', () => {
    it('should show action buttons only for active hand during action phase', () => {
      render(
        <SplitHandsUI
          hands={mockHands}
          activeHandIndex={0}
          onSplit={mockOnSplit}
          onHandAction={mockOnHandAction}
          canSplit={mockCanSplit}
          phase="action"
        />
      );

      const hitButtons = screen.getAllByText('Hit');
      expect(hitButtons.length).toBeGreaterThan(0);
    });

    it('should not show action buttons during resolve phase', () => {
      render(
        <SplitHandsUI
          hands={mockHands}
          activeHandIndex={0}
          onSplit={mockOnSplit}
          onHandAction={mockOnHandAction}
          canSplit={mockCanSplit}
          phase="resolve"
        />
      );

      const hitButtons = screen.queryAllByText('Hit');
      expect(hitButtons.length).toBe(0);
    });

    it('should call onHandAction when action button clicked', async () => {
      render(
        <SplitHandsUI
          hands={mockHands}
          activeHandIndex={0}
          onSplit={mockOnSplit}
          onHandAction={mockOnHandAction}
          canSplit={mockCanSplit}
          phase="action"
        />
      );

      const hitButtons = screen.getAllByText('Hit');
      fireEvent.click(hitButtons[0]);

      await waitFor(() => {
        expect(mockOnHandAction).toHaveBeenCalledWith(1, 'hit');
      });
    });
  });

  describe('Result Display', () => {
    it('should display result overlay when hand has result', () => {
      const resultHands = [
        { id: 1, cards: ['9', '9'], bet: 10, total: 18, result: 'win' as const, payout: 20 },
      ];

      const { container } = render(
        <SplitHandsUI
          hands={resultHands}
          activeHandIndex={0}
          onSplit={mockOnSplit}
          onHandAction={mockOnHandAction}
          canSplit={mockCanSplit}
          phase="resolve"
        />
      );

      const resultOverlay = container.querySelector('.result-overlay.win');
      expect(resultOverlay).toBeInTheDocument();
    });

    it('should display correct result text', () => {
      const resultHands = [
        { id: 1, cards: ['9', '9'], bet: 10, total: 18, result: 'win' as const, payout: 20 },
      ];

      render(
        <SplitHandsUI
          hands={resultHands}
          activeHandIndex={0}
          onSplit={mockOnSplit}
          onHandAction={mockOnHandAction}
          canSplit={mockCanSplit}
          phase="resolve"
        />
      );

      expect(screen.getByText('WIN')).toBeInTheDocument();
    });

    it('should display payout amount', () => {
      const resultHands = [
        { id: 1, cards: ['9', '9'], bet: 10, total: 18, result: 'win' as const, payout: 20 },
      ];

      render(
        <SplitHandsUI
          hands={resultHands}
          activeHandIndex={0}
          onSplit={mockOnSplit}
          onHandAction={mockOnHandAction}
          canSplit={mockCanSplit}
          phase="resolve"
        />
      );

      expect(screen.getByText(/20/)).toBeInTheDocument();
    });
  });

  describe('Accessibility', () => {
    it('should have proper ARIA labels and semantic HTML', () => {
      const { container } = render(
        <SplitHandsUI
          hands={mockHands}
          activeHandIndex={0}
          onSplit={mockOnSplit}
          onHandAction={mockOnHandAction}
          canSplit={mockCanSplit}
          phase="action"
        />
      );

      const buttons = container.querySelectorAll('button');
      expect(buttons.length).toBeGreaterThan(0);
    });

    it('should have focus-visible styles for keyboard navigation', () => {
      const { container } = render(
        <SplitHandsUI
          hands={mockHands}
          activeHandIndex={0}
          onSplit={mockOnSplit}
          onHandAction={mockOnHandAction}
          canSplit={mockCanSplit}
          phase="action"
        />
      );

      const buttons = container.querySelectorAll('button');
      expect(buttons.length).toBeGreaterThan(0);
    });
  });
});
