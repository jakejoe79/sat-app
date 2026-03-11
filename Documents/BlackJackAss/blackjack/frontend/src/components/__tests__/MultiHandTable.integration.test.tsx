/**
 * Integration tests for split hands workflow
 * Tests complete split workflow: deal pair → split → play hand A → play hand B → dealer turn
 */
import React from 'react';
import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MultiHandTable } from '../MultiHandTable';

describe('MultiHandTable - Split Hands Integration', () => {
  beforeEach(() => {
    // Mock fetch for API calls
    global.fetch = vi.fn();
  });

  afterEach(() => {
    vi.clearAllMocks();
  });

  describe('Split Workflow', () => {
    it('should display split hands UI when split is initiated', async () => {
      const mockFetch = global.fetch as any;
      
      // Mock session creation
      mockFetch.mockResolvedValueOnce({
        ok: true,
        json: async () => ({ session_id: 'test-session-123' })
      });

      // Mock split API response
      mockFetch.mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          success: true,
          split_hands: [
            {
              hand_id: 'split-1',
              cards: [{ rank: '9', suit: 'H' }],
              bet: 10,
              split_depth: 1,
              is_ace_split: false
            },
            {
              hand_id: 'split-2',
              cards: [{ rank: '9', suit: 'D' }],
              bet: 10,
              split_depth: 1,
              is_ace_split: false
            }
          ],
          new_balance: 990
        })
      });

      render(<MultiHandTable />);

      // Wait for session creation
      await waitFor(() => {
        expect(mockFetch).toHaveBeenCalledWith(
          'http://localhost:8000/api/sessions',
          expect.any(Object)
        );
      });

      // Start round
      const dealBtn = screen.getByText('Deal Hands');
      fireEvent.click(dealBtn);

      // Find and click split button for hand 2 (9-9)
      const splitButtons = screen.getAllByText('Split');
      fireEvent.click(splitButtons[0]);

      // Verify split API was called
      await waitFor(() => {
        expect(mockFetch).toHaveBeenCalledWith(
          expect.stringContaining('/split'),
          expect.any(Object)
        );
      });

      // Verify SplitHandsUI is rendered
      await waitFor(() => {
        expect(screen.getByText(/Hand 1 of 2/)).toBeInTheDocument();
      });
    });

    it('should advance to next hand when stand is clicked', async () => {
      const mockFetch = global.fetch as any;
      
      // Mock session creation
      mockFetch.mockResolvedValueOnce({
        ok: true,
        json: async () => ({ session_id: 'test-session-123' })
      });

      // Mock split API response
      mockFetch.mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          success: true,
          split_hands: [
            {
              hand_id: 'split-1',
              cards: [{ rank: '9', suit: 'H' }],
              bet: 10,
              split_depth: 1,
              is_ace_split: false
            },
            {
              hand_id: 'split-2',
              cards: [{ rank: '9', suit: 'D' }],
              bet: 10,
              split_depth: 1,
              is_ace_split: false
            }
          ],
          new_balance: 990
        })
      });

      render(<MultiHandTable />);

      // Wait for session creation
      await waitFor(() => {
        expect(mockFetch).toHaveBeenCalledWith(
          'http://localhost:8000/api/sessions',
          expect.any(Object)
        );
      });

      // Start round and split
      const dealBtn = screen.getByText('Deal Hands');
      fireEvent.click(dealBtn);

      const splitButtons = screen.getAllByText('Split');
      fireEvent.click(splitButtons[0]);

      // Wait for split hands UI
      await waitFor(() => {
        expect(screen.getByText(/Hand 1 of 2/)).toBeInTheDocument();
      });

      // Click stand on first hand
      const standButtons = screen.getAllByText('Stand');
      fireEvent.click(standButtons[0]);

      // Verify hand counter updated to show hand 2
      await waitFor(() => {
        expect(screen.getByText(/Hand 2 of 2/)).toBeInTheDocument();
      });
    });

    it('should proceed to dealer turn after all split hands complete', async () => {
      const mockFetch = global.fetch as any;
      
      // Mock session creation
      mockFetch.mockResolvedValueOnce({
        ok: true,
        json: async () => ({ session_id: 'test-session-123' })
      });

      // Mock split API response
      mockFetch.mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          success: true,
          split_hands: [
            {
              hand_id: 'split-1',
              cards: [{ rank: '9', suit: 'H' }],
              bet: 10,
              split_depth: 1,
              is_ace_split: false
            },
            {
              hand_id: 'split-2',
              cards: [{ rank: '9', suit: 'D' }],
              bet: 10,
              split_depth: 1,
              is_ace_split: false
            }
          ],
          new_balance: 990
        })
      });

      render(<MultiHandTable />);

      // Wait for session creation
      await waitFor(() => {
        expect(mockFetch).toHaveBeenCalledWith(
          'http://localhost:8000/api/sessions',
          expect.any(Object)
        );
      });

      // Start round and split
      const dealBtn = screen.getByText('Deal Hands');
      fireEvent.click(dealBtn);

      const splitButtons = screen.getAllByText('Split');
      fireEvent.click(splitButtons[0]);

      // Wait for split hands UI
      await waitFor(() => {
        expect(screen.getByText(/Hand 1 of 2/)).toBeInTheDocument();
      });

      // Stand on both hands
      let standButtons = screen.getAllByText('Stand');
      fireEvent.click(standButtons[0]);

      await waitFor(() => {
        expect(screen.getByText(/Hand 2 of 2/)).toBeInTheDocument();
      });

      standButtons = screen.getAllByText('Stand');
      fireEvent.click(standButtons[0]);

      // Verify phase changed to resolve
      await waitFor(() => {
        expect(screen.getByText(/RESOLVE/)).toBeInTheDocument();
      });
    });

    it('should preserve bet amount on each split hand', async () => {
      const mockFetch = global.fetch as any;
      const originalBet = 10;
      
      // Mock session creation
      mockFetch.mockResolvedValueOnce({
        ok: true,
        json: async () => ({ session_id: 'test-session-123' })
      });

      // Mock split API response
      mockFetch.mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          success: true,
          split_hands: [
            {
              hand_id: 'split-1',
              cards: [{ rank: '9', suit: 'H' }],
              bet: originalBet,
              split_depth: 1,
              is_ace_split: false
            },
            {
              hand_id: 'split-2',
              cards: [{ rank: '9', suit: 'D' }],
              bet: originalBet,
              split_depth: 1,
              is_ace_split: false
            }
          ],
          new_balance: 990
        })
      });

      render(<MultiHandTable />);

      // Wait for session creation
      await waitFor(() => {
        expect(mockFetch).toHaveBeenCalledWith(
          'http://localhost:8000/api/sessions',
          expect.any(Object)
        );
      });

      // Start round and split
      const dealBtn = screen.getByText('Deal Hands');
      fireEvent.click(dealBtn);

      const splitButtons = screen.getAllByText('Split');
      fireEvent.click(splitButtons[0]);

      // Wait for split hands UI and verify bet amounts
      await waitFor(() => {
        const betAmounts = screen.getAllByText(`$${originalBet}`);
        expect(betAmounts.length).toBeGreaterThanOrEqual(2);
      });
    });

    it('should disable resplit for Ace splits', async () => {
      const mockFetch = global.fetch as any;
      
      // Mock session creation
      mockFetch.mockResolvedValueOnce({
        ok: true,
        json: async () => ({ session_id: 'test-session-123' })
      });

      // Mock split API response for Aces
      mockFetch.mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          success: true,
          split_hands: [
            {
              hand_id: 'split-1',
              cards: [{ rank: 'A', suit: 'H' }],
              bet: 10,
              split_depth: 1,
              is_ace_split: true
            },
            {
              hand_id: 'split-2',
              cards: [{ rank: 'A', suit: 'D' }],
              bet: 10,
              split_depth: 1,
              is_ace_split: true
            }
          ],
          new_balance: 990
        })
      });

      render(<MultiHandTable />);

      // Wait for session creation
      await waitFor(() => {
        expect(mockFetch).toHaveBeenCalledWith(
          'http://localhost:8000/api/sessions',
          expect.any(Object)
        );
      });

      // Start round and split
      const dealBtn = screen.getByText('Deal Hands');
      fireEvent.click(dealBtn);

      const splitButtons = screen.getAllByText('Split');
      fireEvent.click(splitButtons[0]);

      // Wait for split hands UI
      await waitFor(() => {
        expect(screen.getByText(/Hand 1 of 2/)).toBeInTheDocument();
      });

      // Verify split button is disabled for Ace split
      const splitBtn = screen.queryByText('Split');
      if (splitBtn) {
        expect(splitBtn).toBeDisabled();
      }
    });
  });

  describe('Performance Constraints', () => {
    it('should complete split operation within 500ms', async () => {
      const mockFetch = global.fetch as any;
      const startTime = performance.now();
      
      // Mock session creation
      mockFetch.mockResolvedValueOnce({
        ok: true,
        json: async () => ({ session_id: 'test-session-123' })
      });

      // Mock split API response
      mockFetch.mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          success: true,
          split_hands: [
            {
              hand_id: 'split-1',
              cards: [{ rank: '9', suit: 'H' }],
              bet: 10,
              split_depth: 1,
              is_ace_split: false
            },
            {
              hand_id: 'split-2',
              cards: [{ rank: '9', suit: 'D' }],
              bet: 10,
              split_depth: 1,
              is_ace_split: false
            }
          ],
          new_balance: 990
        })
      });

      render(<MultiHandTable />);

      // Wait for session creation
      await waitFor(() => {
        expect(mockFetch).toHaveBeenCalledWith(
          'http://localhost:8000/api/sessions',
          expect.any(Object)
        );
      });

      // Start round and split
      const dealBtn = screen.getByText('Deal Hands');
      fireEvent.click(dealBtn);

      const splitButtons = screen.getAllByText('Split');
      fireEvent.click(splitButtons[0]);

      // Wait for split to complete
      await waitFor(() => {
        expect(screen.getByText(/Hand 1 of 2/)).toBeInTheDocument();
      });

      const endTime = performance.now();
      const duration = endTime - startTime;

      // Assert split completed within 500ms
      expect(duration).toBeLessThan(500);
    });
  });
});
