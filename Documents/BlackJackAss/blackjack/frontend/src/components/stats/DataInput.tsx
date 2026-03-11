import { useState } from "react";
import { useIngestHand } from "../../queries/useIngestHand";
import { useRules } from "../../queries/useRules";
import type { DataPoint } from "../../entities/DataPoint";

interface DataInputProps {
  sessionId: string;
}

/**
 * Helper to safely parse numeric input
 */
function toNum(s: string, fallback: number): number {
  const n = Number(s);
  return Number.isFinite(n) ? n : fallback;
}

export function DataInput({ sessionId }: DataInputProps) {
  const [form, setForm] = useState({
    rulesId: "8D_H17_DAS_LS_3to2",
    playerKey: "12v6",
    dealerUpcard: "6",
    userAction: "STAND",
    outcome: "WIN",
    betUnits: 1,
    netUnits: 1,
  });

  const { data: rules } = useRules();
  const ingestHand = useIngestHand(sessionId);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const event: Partial<DataPoint> = {
      ts: Math.floor(Date.now() / 1000), // epoch seconds
      rulesId: form.rulesId,
      playerKey: form.playerKey,
      dealerUpcard: form.dealerUpcard,
      userAction: form.userAction,
      outcome: form.outcome,
      netUnits: form.netUnits,
      betUnits: form.betUnits,
      source: "manual",
    };
    ingestHand.mutate(event);
    // Reset form using functional update
    setForm((prev) => ({
      ...prev,
      outcome: "WIN",
      netUnits: 1,
    }));
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-4 bg-zinc-800 p-4 rounded border border-zinc-700">
      <h3 className="text-lg font-bold">Log Hand</h3>

      <div>
        <label className="block text-sm font-medium mb-1">Rules</label>
        <select
          value={form.rulesId}
          onChange={(e) => setForm({ ...form, rulesId: e.target.value })}
          className="w-full px-3 py-2 bg-zinc-700 border border-zinc-600 rounded text-white"
        >
          {rules?.map((r) => (
            <option key={r.rulesId} value={r.rulesId}>
              {r.rulesId}
            </option>
          ))}
        </select>
      </div>

      <div className="grid grid-cols-2 gap-4">
        <div>
          <label className="block text-sm font-medium mb-1">Player Key</label>
          <input
            type="text"
            value={form.playerKey}
            onChange={(e) => setForm({ ...form, playerKey: e.target.value })}
            placeholder="e.g., 12v6"
            className="w-full px-3 py-2 bg-zinc-700 border border-zinc-600 rounded text-white"
          />
        </div>
        <div>
          <label className="block text-sm font-medium mb-1">Dealer Upcard</label>
          <input
            type="text"
            value={form.dealerUpcard}
            onChange={(e) => setForm({ ...form, dealerUpcard: e.target.value })}
            placeholder="e.g., 6"
            className="w-full px-3 py-2 bg-zinc-700 border border-zinc-600 rounded text-white"
          />
        </div>
      </div>

      <div className="grid grid-cols-2 gap-4">
        <div>
          <label className="block text-sm font-medium mb-1">Action</label>
          <select
            value={form.userAction}
            onChange={(e) => setForm({ ...form, userAction: e.target.value })}
            className="w-full px-3 py-2 bg-zinc-700 border border-zinc-600 rounded text-white"
          >
            <option>HIT</option>
            <option>STAND</option>
          </select>
        </div>
        <div>
          <label className="block text-sm font-medium mb-1">Outcome</label>
          <select
            value={form.outcome}
            onChange={(e) => setForm({ ...form, outcome: e.target.value })}
            className="w-full px-3 py-2 bg-zinc-700 border border-zinc-600 rounded text-white"
          >
            <option>WIN</option>
            <option>LOSS</option>
            <option>PUSH</option>
            <option>BJ</option>
          </select>
        </div>
      </div>

      <div className="grid grid-cols-2 gap-4">
        <div>
          <label className="block text-sm font-medium mb-1">Bet Units</label>
          <input
            type="number"
            step="0.1"
            value={form.betUnits}
            onChange={(e) => setForm({ ...form, betUnits: toNum(e.target.value, 1) })}
            className="w-full px-3 py-2 bg-zinc-700 border border-zinc-600 rounded text-white"
          />
        </div>
        <div>
          <label className="block text-sm font-medium mb-1">Net Units</label>
          <input
            type="number"
            step="0.1"
            value={form.netUnits}
            onChange={(e) => setForm({ ...form, netUnits: toNum(e.target.value, 1) })}
            className="w-full px-3 py-2 bg-zinc-700 border border-zinc-600 rounded text-white"
          />
        </div>
      </div>

      <button
        type="submit"
        disabled={ingestHand.isLoading}
        className="w-full px-4 py-2 bg-blue-600 hover:bg-blue-700 rounded font-medium disabled:opacity-50"
      >
        {ingestHand.isLoading ? "Logging..." : "Log Hand"}
      </button>

      {ingestHand.isSuccess && (
        <div className="text-green-500 text-sm">✓ Hand logged</div>
      )}
      {ingestHand.isError && (
        <div className="text-red-500 text-sm">
          Error: {(ingestHand.error as Error)?.message}
        </div>
      )}
    </form>
  );
}
