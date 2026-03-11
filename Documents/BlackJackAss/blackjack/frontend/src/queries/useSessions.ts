import { useQuery, useMutation, useQueryClient } from "react-query";
import { createSession, listSessions, deleteSession, resetSession } from "../api/sessions";
import { qk } from "./keys";

/**
 * List all sessions
 */
export function useSessions() {
  return useQuery(qk.sessions, listSessions);
}

/**
 * Create a new session
 */
export function useCreateSession() {
  const qc = useQueryClient();
  return useMutation(createSession, {
    onSuccess: () => qc.invalidateQueries(qk.sessions),
  });
}

/**
 * Delete a session
 */
export function useDeleteSession() {
  const qc = useQueryClient();
  return useMutation(deleteSession, {
    onSuccess: () => qc.invalidateQueries(qk.sessions),
  });
}

/**
 * Reset a session (clear events + stats)
 */
export function useResetSession() {
  const qc = useQueryClient();
  return useMutation((id: string) => resetSession(id), {
    onSuccess: (_res, id) => qc.invalidateQueries(qk.snapshot(id)),
  });
}
