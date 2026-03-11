import { create } from 'zustand';

/**
 * Global app state - minimal, only activeDatasetId
 * Everything else is query-driven (sessions, snapshot, rules)
 */
interface AppStore {
  activeDatasetId: string | null;
  setActiveDatasetId: (id: string | null) => void;
}

export const useAppStore = create<AppStore>((set) => ({
  activeDatasetId: null,
  setActiveDatasetId: (id) => set({ activeDatasetId: id }),
}));
