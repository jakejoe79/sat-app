import type { AccumulatorSnapshot } from "../../stats/AccumulatorSnapshot";

type Props = {
  snapshot: AccumulatorSnapshot | undefined;
  isLoading?: boolean;
};

export function CumulativeNetSparkline({ snapshot, isLoading }: Props) {
  if (isLoading) {
    return (
      <div className="bg-zinc-800 p-4 rounded border border-zinc-700 animate-pulse">
        <div className="h-4 w-32 bg-zinc-700 rounded mb-2" />
        <div className="h-16 bg-zinc-700 rounded" />
      </div>
    );
  }

  const series = snapshot?.series?.cumulativeNet;
  if (!series || series.length === 0) {
    return (
      <div className="bg-zinc-800 p-4 rounded border border-zinc-700 text-zinc-400 text-sm">
        No cumulative data yet
      </div>
    );
  }

  // Get min/max for scaling
  const values = series.map((p) => p.cumulative_units);
  const minVal = Math.min(...values, 0);
  const maxVal = Math.max(...values, 0);
  const range = maxVal - minVal || 1;

  // SVG dimensions
  const width = 400;
  const height = 80;
  const padding = 8;
  const chartWidth = width - 2 * padding;
  const chartHeight = height - 2 * padding;

  // Scale functions
  const scaleX = (i: number) => padding + (i / (series.length - 1 || 1)) * chartWidth;
  const scaleY = (val: number) => {
    const normalized = (val - minVal) / range;
    return padding + chartHeight - normalized * chartHeight;
  };

  // Build path
  const points = series.map((p, i) => `${scaleX(i)},${scaleY(p.cumulative_units)}`).join(" ");
  const pathD = `M ${points}`;

  // Get final value and color
  const finalValue = values[values.length - 1];
  const isPositive = finalValue >= 0;
  const lineColor = isPositive ? "rgb(34, 197, 94)" : "rgb(239, 68, 68)"; // green or red
  const fillColor = isPositive ? "rgba(34, 197, 94, 0.1)" : "rgba(239, 68, 68, 0.1)";

  // Stats
  const stats = snapshot.series.seriesStats;
  const peak = stats.peak || 0;
  const maxDrawdown = stats.max_drawdown || 0;
  const currentStreak = stats.current_streak || 0;

  return (
    <div className="bg-zinc-800 p-4 rounded border border-zinc-700">
      <div className="flex items-baseline justify-between mb-3">
        <h3 className="text-lg font-bold">Cumulative Net</h3>
        <div className="text-sm text-zinc-400">
          {series.length} hands
        </div>
      </div>

      {/* Sparkline */}
      <svg width={width} height={height} className="w-full mb-3">
        {/* Grid lines */}
        <line
          x1={padding}
          y1={scaleY(0)}
          x2={width - padding}
          y2={scaleY(0)}
          stroke="rgb(63, 63, 70)"
          strokeWidth="1"
          strokeDasharray="4"
        />

        {/* Fill area */}
        <path
          d={`${pathD} L ${scaleX(series.length - 1)},${scaleY(0)} Z`}
          fill={fillColor}
        />

        {/* Line */}
        <polyline
          points={points}
          fill="none"
          stroke={lineColor}
          strokeWidth="2"
          strokeLinecap="round"
          strokeLinejoin="round"
        />

        {/* Peak marker */}
        {peak !== 0 && (
          <circle
            cx={scaleX(series.findIndex((p) => p.cumulative_units === peak))}
            cy={scaleY(peak)}
            r="3"
            fill="rgb(34, 197, 94)"
            opacity="0.7"
          />
        )}

        {/* Current point */}
        <circle
          cx={scaleX(series.length - 1)}
          cy={scaleY(finalValue)}
          r="3"
          fill={lineColor}
        />
      </svg>

      {/* Stats grid */}
      <div className="grid grid-cols-3 gap-2 text-sm">
        <div className="bg-zinc-700/40 p-2 rounded">
          <div className="text-zinc-400 text-xs">Final</div>
          <div className={`font-bold tabular-nums ${isPositive ? "text-green-500" : "text-red-400"}`}>
            {finalValue.toFixed(2)}
          </div>
        </div>

        <div className="bg-zinc-700/40 p-2 rounded">
          <div className="text-zinc-400 text-xs">Peak</div>
          <div className="font-bold text-green-500 tabular-nums">
            {peak.toFixed(2)}
          </div>
        </div>

        <div className="bg-zinc-700/40 p-2 rounded">
          <div className="text-zinc-400 text-xs">Max Drawdown</div>
          <div className="font-bold text-red-400 tabular-nums">
            {maxDrawdown.toFixed(2)}
          </div>
        </div>
      </div>

      {/* Streak info */}
      {currentStreak !== 0 && (
        <div className="mt-2 text-xs text-zinc-400">
          Current streak: <span className="font-bold">{currentStreak}</span>{" "}
          {currentStreak > 0 ? "wins" : "losses"}
        </div>
      )}
    </div>
  );
}
