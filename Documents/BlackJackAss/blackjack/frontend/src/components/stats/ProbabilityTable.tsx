import { useMemo, useState } from "react";
import type { AccumulatorSnapshot } from "../../stats/AccumulatorSnapshot";

interface ProbabilityTableProps {
  snapshot: AccumulatorSnapshot | undefined;
  isLoading?: boolean;
}

type DistributionKey = "outcomes" | "actions" | "sources";

const DIST_KEYS: DistributionKey[] = ["outcomes", "actions", "sources"];

export function ProbabilityTable({ snapshot, isLoading }: ProbabilityTableProps) {
  const [selectedDist, setSelectedDist] = useState<DistributionKey>("outcomes");

  if (isLoading) {
    return (
      <div className="bg-zinc-800 p-4 rounded border border-zinc-700">
        <div className="h-32 flex items-center justify-center text-zinc-400">
          Loading...
        </div>
      </div>
    );
  }

  if (!snapshot?.distributions) {
    return (
      <div className="bg-zinc-800 p-4 rounded border border-zinc-700">
        <h3 className="text-lg font-bold mb-4">Distributions</h3>
        <div className="text-zinc-400 text-sm">No distribution data</div>
      </div>
    );
  }

  const dist = snapshot.distributions[selectedDist];

  if (!dist?.frequencies || dist.frequencies.length === 0) {
    return (
      <div className="bg-zinc-800 p-4 rounded border border-zinc-700">
        <h3 className="text-lg font-bold mb-4">Distributions</h3>
        <div className="text-zinc-400 text-sm">No data for {selectedDist}</div>
      </div>
    );
  }

  const rows = useMemo(() => {
    return [...dist.frequencies].sort((a, b) => b.count - a.count);
  }, [dist.frequencies]);

  return (
    <div className="bg-zinc-800 p-4 rounded border border-zinc-700">
      <div className="flex items-baseline justify-between mb-4">
        <h3 className="text-lg font-bold">Distributions</h3>
        <div className="text-xs text-zinc-400 tabular-nums">total: {dist.total}</div>
      </div>

      <div className="mb-4 flex gap-2">
        {DIST_KEYS.map((key) => (
          <button
            key={key}
            onClick={() => setSelectedDist(key)}
            className={`px-3 py-1 rounded text-sm font-medium transition-colors ${
              selectedDist === key
                ? "bg-green-600 text-white"
                : "bg-zinc-700 text-zinc-300 hover:bg-zinc-600"
            }`}
          >
            {titleCase(key)}
          </button>
        ))}
      </div>

      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-zinc-700">
              <th className="text-left py-2 px-2">Item</th>
              <th className="text-right py-2 px-2">Count</th>
              <th className="text-right py-2 px-2">Probability</th>
              <th className="py-2 px-2 w-40"> </th>
            </tr>
          </thead>
          <tbody>
            {rows.map((freq) => {
              const pct = freq.probability * 100;
              return (
                <tr key={freq.key} className="border-b border-zinc-700 hover:bg-zinc-700/50">
                  <td className="py-2 px-2">{freq.key}</td>
                  <td className="text-right py-2 px-2 tabular-nums">{freq.count}</td>
                  <td
                    className={`text-right py-2 px-2 tabular-nums ${probColor(
                      selectedDist,
                      freq.key
                    )}`}
                  >
                    {pct.toFixed(1)}%
                  </td>
                  <td className="py-2 px-2">
                    <div className="h-2 bg-zinc-700 rounded overflow-hidden">
                      <div
                        className={barColor(selectedDist, freq.key)}
                        style={{ width: `${Math.min(100, Math.max(0, pct))}%` }}
                      />
                    </div>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}

function titleCase(s: string): string {
  return s.charAt(0).toUpperCase() + s.slice(1);
}

function probColor(kind: DistributionKey, key: string): string {
  if (kind !== "outcomes") return "text-green-500";
  if (key === "WIN") return "text-green-500";
  if (key === "LOSS") return "text-red-400";
  return "text-zinc-200";
}

function barColor(kind: DistributionKey, key: string): string {
  if (kind !== "outcomes") return "bg-green-600";
  if (key === "WIN") return "bg-green-600";
  if (key === "LOSS") return "bg-red-500";
  return "bg-zinc-400";
}
