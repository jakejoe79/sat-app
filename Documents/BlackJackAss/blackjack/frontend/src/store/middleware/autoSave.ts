import { StoreApi } from 'zustand';

/**
 * Auto-save middleware that throttles session saves
 * Prevents excessive localStorage writes while ensuring state is persisted
 */
export const autoSaveMiddleware =
  (config: { throttleMs: number }) =>
  (fn: Function) =>
  (set: Function, get: Function, api: StoreApi<any>) => {
    let timeoutId: NodeJS.Timeout | null = null;

    const throttledSave = () => {
      if (timeoutId) clearTimeout(timeoutId);
      timeoutId = setTimeout(() => {
        get().saveSession();
      }, config.throttleMs);
    };

    return fn(
      (args: any) => {
        set(args);
        throttledSave();
      },
      get,
      api
    );
  };
