import { useSessions, useCreateSession, useDeleteSession } from "../../queries/useSessions";
import { useAppStore } from "../../store/appStore";

export function DatasetSelector() {
  const { data: datasets, isLoading } = useSessions();
  const createSession = useCreateSession();
  const deleteSession = useDeleteSession();
  
  const activeId = useAppStore((s) => s.activeDatasetId);
  const setActiveId = useAppStore((s) => s.setActiveDatasetId);

  const handleCreate = () => {
    createSession.mutate(
      { session_type: "manual", storage: "memory" },
      {
        onSuccess: (newDataset) => {
          setActiveId(newDataset.id);
        },
      }
    );
  };

  const handleDelete = () => {
    if (!activeId) return;

    deleteSession.mutate(activeId, {
      onSuccess: () => {
        // Optimistic: pick next dataset client-side (if we have the list)
        const remaining = (datasets ?? []).filter((d) => d.id !== activeId);
        setActiveId(remaining[0]?.id ?? null);
      },
    });
  };

  return (
    <div className="space-y-4 bg-zinc-800 p-4 rounded border border-zinc-700">
      <h3 className="text-lg font-bold">Dataset</h3>

      <div>
        <label className="block text-sm font-medium mb-2">Select Session</label>
        <select
          value={activeId || ""}
          onChange={(e) => setActiveId(e.target.value || null)}
          className="w-full px-3 py-2 bg-zinc-700 border border-zinc-600 rounded text-white"
          disabled={isLoading}
        >
          <option value="">-- Select session --</option>
          {datasets?.map((d) => (
            <option key={d.id} value={d.id}>
              {d.type} · {d.storage} · {d.hands} hands
            </option>
          ))}
        </select>
      </div>

      <button
        onClick={handleCreate}
        disabled={createSession.isLoading}
        className="w-full px-4 py-2 bg-green-600 hover:bg-green-700 rounded font-medium disabled:opacity-50"
      >
        {createSession.isLoading ? "Creating..." : "New Session"}
      </button>

      {activeId && (
        <button
          onClick={handleDelete}
          disabled={deleteSession.isLoading}
          className="w-full px-4 py-2 bg-red-600 hover:bg-red-700 rounded font-medium disabled:opacity-50"
        >
          {deleteSession.isLoading ? "Deleting..." : "Delete Session"}
        </button>
      )}

      {createSession.isError && (
        <div className="text-red-500 text-sm">
          Error: {(createSession.error as Error)?.message}
        </div>
      )}
    </div>
  );
}
