/**
 * Raw backend response from GET /api/sessions
 * Locked to actual SessionManager.list_sessions() payload
 */
export type Dataset = {
  session_id: string;
  type: "manual" | "sim" | string;
  storage: "memory" | "tempdb" | string;
  created_at: number; // epoch seconds (float)
  hands: number;
};
