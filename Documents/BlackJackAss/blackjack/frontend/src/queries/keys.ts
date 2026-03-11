/**
 * React Query key factory for consistent cache keys
 */
export const qk = {
  sessions: ["sessions"] as const,
  snapshot: (id: string) => ["snapshot", id] as const,
  rules: ["rules"] as const,
};
