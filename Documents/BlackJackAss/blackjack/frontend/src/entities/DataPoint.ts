/**
 * DataPoint represents a HandResolvedEvent from the backend.
 * Maps to the request/response for POST /api/sessions/{id}/events
 * and POST /api/phase1/sessions/{id}/simulate
 */
export type DataPoint = {
  ts: number; // Unix timestamp (seconds)
  rulesId: string;
  playerKey: string;
  dealerUpcard: string | number;
  userAction: string;
  outcome: string;
  netUnits: number;
  betUnits: number;
  source: string;

  // Optional fields
  recommendedAction?: string;
  recommendedEv?: number;
  casinoLabel?: string;
  playerTotal?: number;
  dealerTotal?: number;
  playerBusted?: boolean;
  dealerBusted?: boolean;
};
