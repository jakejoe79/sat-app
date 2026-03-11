/**
 * Session persistence types for blackjack game state
 */

export interface Card {
  rank: string;
  suit: string;
}

export interface PlayerHand {
  id: number;
  cards: Card[];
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
}

export interface DealerHand {
  cards: Card[];
  holeCard?: Card;
  total: number;
  busted: boolean;
}

export interface GameStateSnapshot {
  phase: 'DEAL' | 'ACTION' | 'DEALER' | 'RESOLVE';
  playerHands: PlayerHand[];
  dealerHand: DealerHand;
  currentHandIndex: number;
  deck: Card[];
}

export interface StrategyStateSnapshot {
  runningCount: number;
  cardsSeen: number;
  bankroll: number;
  kellyFraction: number; // 0.25 = 1/4 Kelly
}

export interface GameSession {
  sessionId: string;
  timestamp: number;
  gameState: GameStateSnapshot;
  strategyState: StrategyStateSnapshot;
  checksum: string;
}

export interface PersistConfig {
  key: string;
  version: number;
  throttleMs: number;
}
