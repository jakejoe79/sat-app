import { useState } from "react";
import { useSimulate } from "../../queries/useSimulate";
import { useRules } from "../../queries/useRules";

interface SimulatePanelProps {
  sessionId: string;
}

export function SimulatePanel({ sessionId }: SimulatePanelProps) {
  const [numHands, setNumHands] = useState(100);
  const [rulesId, setRulesId] = useState("8D_H17_DAS_LS_3to2");

  const { data: rules } = useRules();
  const simulate = useSimulate(sessionId);

  const handleSimulate = () => {
    simulate.mutate({ rules_id: rulesId, num_hands: numHands });
  };

  return (
    <div className="space-y-4 bg-zinc-800 p-4 rounded border border-zinc-700">
      <h3 className="text-lg font-bold">Simulate Hands</h3>

      <div>
        <label className="block text-sm font-medium mb-1">Rules</label>
        <select
          value={rulesId}
          onChange={(e) => setRulesId(e.target.value)}
          className="w-full px-3 py-2 bg-zinc-700 border border-zinc-600 rounded text-white"
        >
          {rules?.map((r) => (
            <option key={r.rulesId} value={r.rulesId}>
              {r.rulesId}
            </option>
          ))}
        </select>
      </div>

      <div>
        <label className="block text-sm font-medium mb-1">Number of Hands</label>
        <input
          type="number"
          value={numHands}
          onChange={(e) => setNumHands(parseInt(e.target.value))}
          min="1"
          max="100000"
          className="w-full px-3 py-2 bg-zinc-700 border border-zinc-600 rounded text-white"
        />
      </div>

      <button
        onClick={handleSimulate}
        disabled={simulate.isLoading}
        className="w-full px-4 py-2 bg-purple-600 hover:bg-purple-700 rounded font-medium disabled:opacity-50"
      >
        {simulate.isLoading ? "Simulating..." : `Simulate ${numHands} Hands`}
      </button>

      {simulate.isSuccess && (
        <div className="text-green-500 text-sm">
          ✓ Simulated {simulate.data?.hands_simulated} hands
        </div>
      )}
      {simulate.isError && (
        <div className="text-red-500 text-sm">
          Error: {(simulate.error as Error)?.message}
        </div>
      )}
    </div>
  );
}
