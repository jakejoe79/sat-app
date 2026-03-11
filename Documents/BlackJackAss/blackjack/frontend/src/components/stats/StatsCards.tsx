import type { AccumulatorSnapshot } from "../../stats/AccumulatorSnapshot";

interface StatsCardsProps {
  snapshot: AccumulatorSnapshot | undefined;
  isLoading?: boolean;
}

export function StatsCards({ snapshot, isLoading }: StatsCardsProps) {
  if (isLoading) {
    return (
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        {[1, 2, 3, 4].map((i) => (
          <div key={i} className="bg-zinc-800 p-4 rounded border border-zinc-700 animate-pulse">
            <div className="h-4 bg-zinc-700 rounded mb-2" />
            <div className="h-6 bg-zinc-700 rounded" />
          </div>
        ))}
      </div>
    );
  }

  if (!snapshot?.kpis) {
    return (
      <div className="bg-zinc-800 p-4 rounded border border-zinc-700 text-zinc-400 text-sm">
        No data yet
      </div>
    );
  }

  const { kpis } = snapshot;

  return (
    <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
      <Card label="Hands" value={kpis.hands} />
      <Card label="Net Units" value={kpis.netUnitsTotal.toFixed(2)} />
      <Card label="Avg/Hand" value={kpis.netUnitsPerHand.toFixed(2)} />
      <Card label="Std Dev" value={kpis.stdDevPerHand.toFixed(2)} />
    </div>
  );
}

function Card({ label, value }: { label: string; value: string | number }) {
  return (
    <div className="bg-zinc-800 p-4 rounded border border-zinc-700">
      <div className="text-xs text-zinc-400 mb-1">{label}</div>
      <div className="text-2xl font-bold text-green-500">{value}</div>
    </div>
  );
}
