import { http } from "./http";
import type { Dataset } from "../entities/Dataset";
import type { DataPoint } from "../entities/DataPoint";
import type { AccumulatorSnapshot } from "../stats/AccumulatorSnapshot";

const API_BASE = "http://localhost:8000/api";

/**
 * UI-friendly normalized dataset (session_id → id, snake_case → camelCase)
 */
export type DatasetUI = {
  id: string;
  type: Dataset["type"];
  storage: Dataset["storage"];
  createdAt: number;
  hands: number;
};

/**
 * Normalize backend Dataset to UI-friendly DatasetUI
 */
function normalizeDataset(raw: Dataset): DatasetUI {
  return {
    id: raw.session_id,
    type: raw.type,
    storage: raw.storage,
    createdAt: raw.created_at,
    hands: raw.hands,
  };
}

export async function listSessions(): Promise<DatasetUI[]> {
  const rows = await http<Dataset[]>(`${API_BASE}/sessions`);
  return rows.map(normalizeDataset);
}

export async function createSession(body?: {
  session_type?: string;
  storage?: string;
  rolling_limit?: number;
}): Promise<DatasetUI> {
  const res = await http<Dataset>(`${API_BASE}/sessions`, {
    method: "POST",
    body: JSON.stringify(body ?? { session_type: "manual", storage: "memory" }),
  });
  return normalizeDataset(res);
}

export function getSnapshot(sessionId: string) {
  return http<AccumulatorSnapshot>(`${API_BASE}/sessions/${sessionId}/snapshot`);
}

export function ingestHand(sessionId: string, event: Partial<DataPoint>) {
  return http<{ ok: true }>(`${API_BASE}/sessions/${sessionId}/events`, {
    method: "POST",
    body: JSON.stringify(event),
  });
}

export function deleteSession(sessionId: string) {
  return http<{ ok: true }>(`${API_BASE}/sessions/${sessionId}`, {
    method: "DELETE",
  });
}

export function resetSession(sessionId: string) {
  return http<{ ok: true }>(`${API_BASE}/sessions/${sessionId}/reset`, {
    method: "POST",
  });
}
