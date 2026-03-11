import { create } from 'zustand';
import { persist } from 'zustand/middleware';
import crypto from 'crypto-js';

/**
 * Game state interface with all properties needed for persistence
 */
export interface Hand {
  id: number;
  cards: string[];
  bet: number;
  splitDepth: number;
  isSplit?: boolean;
  action?: string;
  result?: string;
  payout?: number;
  surrendered?: boolean;
  insuranceTaken?: boolean;
  insuranceAmount?: number;
  actionHistory?: string[];
  total?: number | number[];
  advice?: string;
  splitAnalysis?: {
    ev: number;
    correct: boolean;
  };
}

export interface DealerResult {
  holeCard?: string;
  finalHand?: string[];
  total: number;
  busted: boolean;
}

export interface SessionKPIs {
  totalBet: number;
  totalPayout: number;
  netProfit: number;
  accuracy: number;
}

export interface StrategyState {
  runningCount: number;
  cardsSeen: number;
  bankroll: number;
  kellyFraction: number; // 0.25 = 1/4 Kelly
  trueCount: number;
  decksRemaining: number;
}

export interface GameState {
  // Session info
  sessionId: string;
  lastSaved: number;

  // Player state
  playerBalance: number;

  // Game state
  currentHands: Hand[];
  dealerCards: string[];
  dealerResult: DealerResult | null;
  gamePhase: 'deal' | 'action' | 'resolve';

  // Split state
  splitHands: Hand[];
  currentHandIndex: number;

  // Insurance state
  showInsurance: boolean;
  insuranceHandId: number | null;

  // Strategy state
  strategyState: StrategyState;

  // UI state
  loading: boolean;
  error: string | null;

  // Session KPIs
  sessionKPIs: SessionKPIs | null;

  // Checksum for validation
  checksum: string;
}

export interface GameStore extends GameState {
  // Actions
  updateBalance: (balance: number) => void;
  updateHands: (hands: Hand[]) => void;
  updateDealerCards: (cards: string[]) => void;
  updateGamePhase: (phase: 'deal' | 'action' | 'resolve') => void;
  updateDealerResult: (result: DealerResult | null) => void;
  updateSplitHands: (hands: Hand[], currentIndex: number) => void;
  updateInsurance: (show: boolean, handId: number | null) => void;
  updateLoading: (loading: boolean) => void;
  updateError: (error: string | null) => void;
  updateSessionKPIs: (kpis: SessionKPIs | null) => void;
  setSessionId: (id: string) => void;

  // Strategy actions
  updateStrategyState: (state: Partial<StrategyState>) => void;
  updateRunningCount: (count: number) => void;
  updateCardsSeen: (count: number) => void;
  updateBankroll: (amount: number) => void;
  updateKellyFraction: (fraction: number) => void;
  updateTrueCount: (count: number) => void;
  updateDecksRemaining: (decks: number) => void;
  resetStrategyState: () => void;

  // Session management
  saveSession: () => void;
  restoreSession: () => boolean;
  clearSession: () => void;
}

/**
 * Calculate SHA-256 checksum for session validation
 */
function calculateChecksum(state: Omit<GameState, 'checksum'>): string {
  const data = JSON.stringify(state);
  return crypto.SHA256(data).toString();
}

/**
 * Validate session checksum
 */
function validateChecksum(state: GameState): boolean {
  const { checksum, ...data } = state;
  const computed = calculateChecksum(data);
  return checksum === computed;
}

/**
 * Validate session timestamp (reject if > 24 hours old)
 */
function validateTimestamp(lastSaved: number): boolean {
  const now = Date.now();
  const age = now - lastSaved;
  const maxAge = 24 * 60 * 60 * 1000; // 24 hours
  return age <= maxAge;
}

/**
 * Validate player balance (must be between 0 and 1,000,000)
 */
function validateBalance(balance: number): boolean {
  return balance >= 0 && balance <= 1_000_000;
}

/**
 * Validate restored state
 */
function validateRestoredState(state: GameState): boolean {
  // Check checksum
  if (!validateChecksum(state)) {
    console.warn('Session checksum validation failed');
    return false;
  }

  // Check timestamp
  if (!validateTimestamp(state.lastSaved)) {
    console.warn('Session expired (> 24 hours old)');
    return false;
  }

  // Check balance
  if (!validateBalance(state.playerBalance)) {
    console.warn('Session balance out of valid range');
    return false;
  }

  return true;
}

const initialStrategyState: StrategyState = {
  runningCount: 0,
  cardsSeen: 0,
  bankroll: 1000,
  kellyFraction: 0.25, // 1/4 Kelly
  trueCount: 0,
  decksRemaining: 8,
};

const initialState: GameState = {
  sessionId: '',
  lastSaved: Date.now(),
  playerBalance: 1000,
  currentHands: [],
  dealerCards: [],
  dealerResult: null,
  gamePhase: 'deal',
  splitHands: [],
  currentHandIndex: 0,
  showInsurance: false,
  insuranceHandId: null,
  strategyState: initialStrategyState,
  loading: false,
  error: null,
  sessionKPIs: null,
  checksum: '',
};

export const useGameStore = create<GameStore>()(
  persist(
    (set, get) => ({
      ...initialState,

      // Balance actions
      updateBalance: (balance: number) => {
        set((state) => {
          const newState = { ...state, playerBalance: balance };
          return {
            ...newState,
            checksum: calculateChecksum(newState),
            lastSaved: Date.now(),
          };
        });
      },

      // Hands actions
      updateHands: (hands: Hand[]) => {
        set((state) => {
          const newState = { ...state, currentHands: hands };
          return {
            ...newState,
            checksum: calculateChecksum(newState),
            lastSaved: Date.now(),
          };
        });
      },

      // Dealer cards actions
      updateDealerCards: (cards: string[]) => {
        set((state) => {
          const newState = { ...state, dealerCards: cards };
          return {
            ...newState,
            checksum: calculateChecksum(newState),
            lastSaved: Date.now(),
          };
        });
      },

      // Game phase actions
      updateGamePhase: (phase: 'deal' | 'action' | 'resolve') => {
        set((state) => {
          const newState = { ...state, gamePhase: phase };
          return {
            ...newState,
            checksum: calculateChecksum(newState),
            lastSaved: Date.now(),
          };
        });
      },

      // Dealer result actions
      updateDealerResult: (result: DealerResult | null) => {
        set((state) => {
          const newState = { ...state, dealerResult: result };
          return {
            ...newState,
            checksum: calculateChecksum(newState),
            lastSaved: Date.now(),
          };
        });
      },

      // Split hands actions
      updateSplitHands: (hands: Hand[], currentIndex: number) => {
        set((state) => {
          const newState = { ...state, splitHands: hands, currentHandIndex: currentIndex };
          return {
            ...newState,
            checksum: calculateChecksum(newState),
            lastSaved: Date.now(),
          };
        });
      },

      // Insurance actions
      updateInsurance: (show: boolean, handId: number | null) => {
        set((state) => {
          const newState = { ...state, showInsurance: show, insuranceHandId: handId };
          return {
            ...newState,
            checksum: calculateChecksum(newState),
            lastSaved: Date.now(),
          };
        });
      },

      // Loading actions
      updateLoading: (loading: boolean) => {
        set({ loading });
      },

      // Error actions
      updateError: (error: string | null) => {
        set({ error });
      },

      // Session KPIs actions
      updateSessionKPIs: (kpis: SessionKPIs | null) => {
        set((state) => {
          const newState = { ...state, sessionKPIs: kpis };
          return {
            ...newState,
            checksum: calculateChecksum(newState),
            lastSaved: Date.now(),
          };
        });
      },

      // Session ID actions
      setSessionId: (id: string) => {
        set((state) => {
          const newState = { ...state, sessionId: id };
          return {
            ...newState,
            checksum: calculateChecksum(newState),
            lastSaved: Date.now(),
          };
        });
      },

      // Strategy state actions
      updateStrategyState: (updates: Partial<StrategyState>) => {
        set((state) => {
          const newState = {
            ...state,
            strategyState: { ...state.strategyState, ...updates },
          };
          return {
            ...newState,
            checksum: calculateChecksum(newState),
            lastSaved: Date.now(),
          };
        });
      },

      updateRunningCount: (count: number) => {
        set((state) => {
          const newState = {
            ...state,
            strategyState: { ...state.strategyState, runningCount: count },
          };
          return {
            ...newState,
            checksum: calculateChecksum(newState),
            lastSaved: Date.now(),
          };
        });
      },

      updateCardsSeen: (count: number) => {
        set((state) => {
          const newState = {
            ...state,
            strategyState: { ...state.strategyState, cardsSeen: count },
          };
          return {
            ...newState,
            checksum: calculateChecksum(newState),
            lastSaved: Date.now(),
          };
        });
      },

      updateBankroll: (amount: number) => {
        set((state) => {
          const newState = {
            ...state,
            strategyState: { ...state.strategyState, bankroll: amount },
          };
          return {
            ...newState,
            checksum: calculateChecksum(newState),
            lastSaved: Date.now(),
          };
        });
      },

      updateKellyFraction: (fraction: number) => {
        set((state) => {
          const newState = {
            ...state,
            strategyState: { ...state.strategyState, kellyFraction: fraction },
          };
          return {
            ...newState,
            checksum: calculateChecksum(newState),
            lastSaved: Date.now(),
          };
        });
      },

      updateTrueCount: (count: number) => {
        set((state) => {
          const newState = {
            ...state,
            strategyState: { ...state.strategyState, trueCount: count },
          };
          return {
            ...newState,
            checksum: calculateChecksum(newState),
            lastSaved: Date.now(),
          };
        });
      },

      updateDecksRemaining: (decks: number) => {
        set((state) => {
          const newState = {
            ...state,
            strategyState: { ...state.strategyState, decksRemaining: decks },
          };
          return {
            ...newState,
            checksum: calculateChecksum(newState),
            lastSaved: Date.now(),
          };
        });
      },

      resetStrategyState: () => {
        set((state) => {
          const newState = {
            ...state,
            strategyState: initialStrategyState,
          };
          return {
            ...newState,
            checksum: calculateChecksum(newState),
            lastSaved: Date.now(),
          };
        });
      },

      // Manual save action
      saveSession: () => {
        const state = get();
        const stateToSave = { ...state };
        delete (stateToSave as any).checksum;
        const checksum = calculateChecksum(stateToSave as Omit<GameState, 'checksum'>);
        set({
          checksum,
          lastSaved: Date.now(),
        });
      },

      // Restore session from localStorage
      restoreSession: () => {
        try {
          const stored = localStorage.getItem('gameStore');
          if (!stored) {
            return false;
          }

          const state = JSON.parse(stored) as GameState;

          // Validate restored state
          if (!validateRestoredState(state)) {
            localStorage.removeItem('gameStore');
            return false;
          }

          // Restore state
          set(state);
          return true;
        } catch (error) {
          console.error('Failed to restore session:', error);
          localStorage.removeItem('gameStore');
          return false;
        }
      },

      // Clear session
      clearSession: () => {
        localStorage.removeItem('gameStore');
        set(initialState);
      },
    }),
    {
      name: 'gameStore',
      storage: {
        getItem: (name: string) => {
          const item = localStorage.getItem(name);
          return item ? JSON.parse(item) : null;
        },
        setItem: (name: string, value: any) => {
          localStorage.setItem(name, JSON.stringify(value));
        },
        removeItem: (name: string) => {
          localStorage.removeItem(name);
        },
      },
      partialize: (state) => ({
        sessionId: state.sessionId,
        playerBalance: state.playerBalance,
        currentHands: state.currentHands,
        dealerCards: state.dealerCards,
        dealerResult: state.dealerResult,
        gamePhase: state.gamePhase,
        splitHands: state.splitHands,
        currentHandIndex: state.currentHandIndex,
        showInsurance: state.showInsurance,
        insuranceHandId: state.insuranceHandId,
        strategyState: state.strategyState,
        sessionKPIs: state.sessionKPIs,
        lastSaved: state.lastSaved,
        checksum: state.checksum,
      }),
    }
  )
);
