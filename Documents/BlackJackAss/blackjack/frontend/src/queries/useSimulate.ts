import { useMutation, useQueryClient } from "react-query";
import { simulate } from "../api/phase1";
import { qk } from "./keys";

/**
 * Simulate hands and ingest into session
 */
export function useSimulate(sessionId: string) {
  const qc = useQueryClient();
  return useMutation(
    (body: { rules_id: string; num_hands: number; casino_label?: string }) =>
      simulate(sessionId, body),
    {
      onSuccess: (res) => {
        qc.setQueryData(qk.snapshot(sessionId), res.snapshot);
        qc.invalidateQueries(qk.sessions);
      },
    }
  );
}
