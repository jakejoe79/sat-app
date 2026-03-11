import { useMutation, useQueryClient } from "react-query";
import { ingestHand } from "../api/sessions";
import { qk } from "./keys";
import type { DataPoint } from "../entities/DataPoint";

/**
 * Ingest a hand event into a session
 */
export function useIngestHand(sessionId: string) {
  const qc = useQueryClient();
  return useMutation((event: Partial<DataPoint>) => ingestHand(sessionId, event), {
    onSuccess: () => {
      qc.invalidateQueries(qk.snapshot(sessionId));
      qc.invalidateQueries(qk.sessions);
    },
  });
}
