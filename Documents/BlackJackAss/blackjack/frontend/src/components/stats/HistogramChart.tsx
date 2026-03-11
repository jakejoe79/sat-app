import type { AccumulatorSnapshot } from "../../stats/AccumulatorSnapshot";

interface HistogramChartProps {
  snapshot: AccumulatorSnapshot | undefined;
  isLoading?: boolean;
}

export function HistogramChart({ snapshot, isLoading }: HistogramChartProps) {
  if (isLoading) {
    return (
      <div className="bg-zinc-800 p-4 rounded border border-zinc-700">
        <div className="h-32 flex items-center justify-center text-zinc-400">
          Loading...
        </div>
      </div>
    );
  }

  const raw = snapshot?.distributions?.netUnitsHistogram;

  if (!raw || raw.length === 0) {
    return (
      <div className="bg-zinc-800 p-4 rounded border border-zinc-700">
        <h3 className="text-lg font-bold mb-4">Net Units Distribution</h3>
        <div className="text-zinc-400 text-sm">No histogram data</div>
      </div>
    );
  }

  const histogram = [...raw].sort((a, b) => a.bucket - b.bucket);
  const maxCount = Math.max(...histogram.map((h) => h.count), 1);

  return (
    <div className="bg-zinc-800 p-4 rounded border border-zinc-700">
      <div className="flex items-baseline justify-between mb-4">
        <h3 className="text-lg font-bold">Net Units Distribution</h3>
        <div className="text-xs text-zinc-400">count + probability</div>
      </div>

      <div className="space-y-2">
        {histogram.map((b) => {
          const pct = Math.round(b.probability * 1000) / 10; // 1 decimal
          const widthPct = (b.count / maxCount) * 100;

          return (
            <div key={b.bucket} className="flex items-center gap-3">
              <div className="w-12 text-right text-sm text-zinc-300 tabular-nums">
                {formatBucket(b.bucket)}
              </div>

              <div className="flex-1 bg-zinc-700 rounded h-7 relative overflow-hidden">
                <div
                  className={`h-full rounded transition-all ${barColor(b.bucket)}`}
                  style={{ width: `${widthPct}%` }}
                />
                <div className="absolute inset-0 flex items-center justify-center text-xs font-medium tabular-nums text-zinc-50">
                  {b.count} <span className="text-zinc-200 font-normal ml-2">({pct}%)</span>
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

function barColor(bucket: number): string {
  if (bucket > 0) return "bg-green-600";
  if (bucket < 0) return "bg-red-500";
  return "bg-zinc-400";
}

function formatBucket(n: number): string {
  // show + for wins to make it visually obvious
  if (n > 0) return `+${n}`;
  return `${n}`;
}
