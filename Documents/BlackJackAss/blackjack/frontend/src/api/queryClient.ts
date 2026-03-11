import { QueryClient } from 'react-query';

/**
 * Global React Query client with sensible defaults.
 * Stale time: 5 seconds (data is fresh for 5s)
 * Cache time: 10 minutes (keep unused queries for 10m)
 */
export const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 5000,        // 5 seconds
      cacheTime: 10 * 60 * 1000, // 10 minutes (v3 uses cacheTime, not gcTime)
      retry: 1,               // Retry failed requests once
      refetchOnWindowFocus: false, // Don't refetch on window focus
    },
  },
});
