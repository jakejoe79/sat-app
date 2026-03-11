import clsx from "clsx";
import { useState } from "react";
import type { AccumulatorSnapshot, MeanRow, TopRow } from "../../stats/AccumulatorSnapshot";

type Props = {
  snapshot: AccumulatorSnapshot | undefined;
  isLoading?: boolean;
};

type TabType = "spots" | "rulesets" | "casinos";

export function TablesPanel({ snapshot, isLoading }: Props) {
  const [activeTab, setActiveTab] = useState<TabType>("spots");

  if (isLoading) {
    return (
      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
        <SkeletonCard title="Top Spots" />
        <SkeletonCard title="Top Mistakes" />
        <SkeletonCard title="Best / Worst Spots (Mean)" />
      </div>
    );
  }

  if (!snapshot?.tables) {
    return (
      <div className="bg-zinc-800 p-4 rounded border border-zinc-700 text-zinc-400 text-sm">
        No tables data
      </div>
    );
  }

  const { tables } = snapshot;

  return (
    <div className="space-y-6">
      {/* Tab selector */}
      <div className="flex gap-2 border-b border-zinc-700">
        <button
          onClick={() => setActiveTab("spots")}
          className={clsx(
            "px-3 py-2 text-sm font-medium border-b-2 transition",
            activeTab === "spots"
              ? "border-blue-500 text-blue-400"
              : "border-transparent text-zinc-400 hover:text-zinc-300"
          )}
        >
          Spots
        </button>
        <button
          onClick={() => setActiveTab("rulesets")}
          className={clsx(
            "px-3 py-2 text-sm font-medium border-b-2 transition",
            activeTab === "rulesets"
              ? "border-blue-500 text-blue-400"
              : "border-transparent text-zinc-400 hover:text-zinc-300"
          )}
        >
          Rulesets
        </button>
        <button
          onClick={() => setActiveTab("casinos")}
          className={clsx(
            "px-3 py-2 text-sm font-medium border-b-2 transition",
            activeTab === "casinos"
              ? "border-blue-500 text-blue-400"
              : "border-transparent text-zinc-400 hover:text-zinc-300"
          )}
        >
          Casinos
        </button>
      </div>

      {/* Tab content */}
      {activeTab === "spots" && (
        <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
          <Card title="Top Spots">
            <TopList rows={tables.topSpots} emptyLabel="No spots yet" />
          </Card>

          <Card title="Top Mistakes">
            <TopList rows={tables.topMistakes} emptyLabel="No mistakes logged" />
          </Card>

          <Card title="Best / Worst Spots (Mean)">
            <div className="grid grid-cols-1 gap-4">
              <div>
                <div className="text-xs text-zinc-400 mb-2">Best spots</div>
                <MeanTable rows={tables.bestSpotsByMean} kind="best" />
              </div>
              <div>
                <div className="text-xs text-zinc-400 mb-2">Worst spots</div>
                <MeanTable rows={tables.worstSpotsByMean} kind="worst" />
              </div>
            </div>
          </Card>
        </div>
      )}

      {activeTab === "rulesets" && (
        <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
          <Card title="Best Rulesets (Mean)">
            <MeanTable rows={tables.bestRulesetsByMean} kind="best" />
          </Card>

          <Card title="Worst Rulesets (Mean)">
            <MeanTable rows={tables.worstRulesetsByMean} kind="worst" />
          </Card>
        </div>
      )}

      {activeTab === "casinos" && (
        <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
          <Card title="Best Casinos (Mean)">
            <MeanTable rows={tables.bestCasinosByMean} kind="best" />
          </Card>

          <Card title="Worst Casinos (Mean)">
            <MeanTable rows={tables.worstCasinosByMean} kind="worst" />
          </Card>
        </div>
      )}
    </div>
  );
}

function Card({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div className="bg-zinc-800 p-4 rounded border border-zinc-700">
      <div className="flex items-baseline justify-between mb-3">
        <h3 className="text-lg font-bold">{title}</h3>
      </div>
      {children}
    </div>
  );
}

function SkeletonCard({ title }: { title: string }) {
  return (
    <div className="bg-zinc-800 p-4 rounded border border-zinc-700 animate-pulse">
      <div className="h-5 w-40 bg-zinc-700 rounded mb-4" />
      <div className="space-y-2">
        {Array.from({ length: 6 }).map((_, i) => (
          <div key={i} className="h-4 bg-zinc-700 rounded" />
        ))}
      </div>
      <div className="mt-4 h-4 w-24 bg-zinc-700 rounded" />
    </div>
  );
}

function TopList({ rows, emptyLabel }: { rows: TopRow[]; emptyLabel: string }) {
  if (!rows || rows.length === 0) {
    return <div className="text-sm text-zinc-400">{emptyLabel}</div>;
  }

  const maxCount = Math.max(...rows.map((r) => r.count), 1);

  return (
    <div className="space-y-2">
      {rows.slice(0, 10).map((r) => {
        const pct = Math.round(r.probability * 1000) / 10; // 0.1%
        const widthPct = (r.count / maxCount) * 100;

        return (
          <div key={r.key} className="text-sm">
            <div className="flex items-center justify-between gap-3">
              <div className="text-zinc-100 truncate" title={r.key}>
                {r.key}
              </div>
              <div className="text-zinc-300 tabular-nums whitespace-nowrap">
                {r.count} <span className="text-zinc-500">({pct}%)</span>
              </div>
            </div>

            <div className="mt-1 h-2 bg-zinc-700 rounded overflow-hidden">
              <div className="h-full bg-green-600" style={{ width: `${widthPct}%` }} />
            </div>
          </div>
        );
      })}
    </div>
  );
}

function MeanTable({ rows, kind }: { rows: MeanRow[]; kind: "best" | "worst" }) {
  if (!rows || rows.length === 0) {
    return <div className="text-sm text-zinc-400">No data</div>;
  }

  const display = rows.slice(0, 8);

  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm">
        <thead>
          <tr className="border-b border-zinc-700 text-zinc-300">
            <th className="text-left py-2 pr-2">Spot</th>
            <th className="text-right py-2 px-2">n</th>
            <th className="text-right py-2 pl-2">mean</th>
          </tr>
        </thead>
        <tbody>
          {display.map((r) => (
            <tr key={r.key} className="border-b border-zinc-700/60 hover:bg-zinc-700/40">
              <td className="py-2 pr-2 text-zinc-100 truncate" title={r.key}>
                {r.key}
              </td>
              <td className="py-2 px-2 text-right tabular-nums text-zinc-300">{r.count}</td>
              <td
                className={clsx(
                  "py-2 pl-2 text-right tabular-nums font-medium",
                  meanColor(r.mean, kind)
                )}
              >
                {r.mean.toFixed(3)}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function meanColor(mean: number, kind: "best" | "worst") {
  // For "best" table: positive is good (green), negative is bad (red)
  // For "worst" table: still color by sign; worst may be negative.
  if (mean > 0) return "text-green-500";
  if (mean < 0) return "text-red-400";
  return "text-zinc-200";
}
