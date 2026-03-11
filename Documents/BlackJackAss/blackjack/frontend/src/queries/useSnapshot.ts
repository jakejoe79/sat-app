import { useQuery } from "react-query";
import { getSnapshot } from "../api/sessions";
import { qk } from "./keys";

/**
 * Get snapshot for a session
 * Polls every 1 second for live updates
 */
export function useSnapshot(sessionId?: string) {
  return useQuery(
    sessionId ? qk.snapshot(sessionId) : ["snapshot", "none"],
    () => getSnapshot(sessionId as string),
    {
      enabled: !!sessionId,
      refetchInterval: 1000,
      refetchIntervalInBackground: true,
    }
  );
}
