import { useState } from "react";
import { FiDownload } from "react-icons/fi";
import type { AccumulatorSnapshot } from "../../stats/AccumulatorSnapshot";

type Props = {
  snapshot: AccumulatorSnapshot | undefined;
  sessionId: string;
};

type ExportFormat = "json" | "csv";

export function SnapshotExport({ snapshot, sessionId }: Props) {
  const [isExporting, setIsExporting] = useState(false);

  if (!snapshot) {
    return null;
  }

  const exportJSON = () => {
    setIsExporting(true);
    try {
      const data = JSON.stringify(snapshot, null, 2);
      const blob = new Blob([data], { type: "application/json" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `blackjack-snapshot-${sessionId}-${Date.now()}.json`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
    } finally {
      setIsExporting(false);
    }
  };

  const exportCSV = () => {
    setIsExporting(true);
    try {
      const rows: string[] = [];

      // Header
      rows.push("Blackjack Session Export");
      rows.push(`Session ID,${sessionId}`);
      rows.push(`Exported,${new Date().toISOString()}`);
      rows.push("");

      // KPIs
      rows.push("Key Performance Indicators");
      rows.push("Metric,Value");
      const kpis = snapshot.kpis;
      rows.push(`Hands,${kpis.hands}`);
      rows.push(`Net Units Total,${kpis.netUnitsTotal.toFixed(2)}`);
      rows.push(`Net Units Per Hand,${kpis.netUnitsPerHand.toFixed(3)}`);
      rows.push(`Std Dev Per Hand,${kpis.stdDevPerHand.toFixed(3)}`);
      rows.push(`Avg Bet,${kpis.avgBet.toFixed(2)}`);
      rows.push("");

      // Outcomes Distribution
      rows.push("Outcomes Distribution");
      rows.push("Outcome,Count,Probability");
      snapshot.distributions.outcomes.frequencies.forEach((f) => {
        rows.push(`${f.key},${f.count},${(f.probability * 100).toFixed(1)}%`);
      });
      rows.push("");

      // Actions Distribution
      rows.push("Actions Distribution");
      rows.push("Action,Count,Probability");
      snapshot.distributions.actions.frequencies.forEach((f) => {
        rows.push(`${f.key},${f.count},${(f.probability * 100).toFixed(1)}%`);
      });
      rows.push("");

      // Top Spots
      rows.push("Top Spots");
      rows.push("Spot,Count,Probability");
      snapshot.tables.topSpots.slice(0, 20).forEach((r) => {
        rows.push(`${r.key},${r.count},${(r.probability * 100).toFixed(1)}%`);
      });
      rows.push("");

      // Top Mistakes
      rows.push("Top Mistakes");
      rows.push("Spot,Count,Probability");
      snapshot.tables.topMistakes.slice(0, 20).forEach((r) => {
        rows.push(`${r.key},${r.count},${(r.probability * 100).toFixed(1)}%`);
      });
      rows.push("");

      // Best Spots by Mean
      rows.push("Best Spots by Mean");
      rows.push("Spot,Count,Mean,Std Dev");
      snapshot.tables.bestSpotsByMean.slice(0, 20).forEach((r) => {
        rows.push(`${r.key},${r.count},${r.mean.toFixed(3)},${r.stdDev.toFixed(3)}`);
      });
      rows.push("");

      // Worst Spots by Mean
      rows.push("Worst Spots by Mean");
      rows.push("Spot,Count,Mean,Std Dev");
      snapshot.tables.worstSpotsByMean.slice(0, 20).forEach((r) => {
        rows.push(`${r.key},${r.count},${r.mean.toFixed(3)},${r.stdDev.toFixed(3)}`);
      });
      rows.push("");

      // Best Rulesets by Mean
      if (snapshot.tables.bestRulesetsByMean.length > 0) {
        rows.push("Best Rulesets by Mean");
        rows.push("Ruleset,Count,Mean,Std Dev");
        snapshot.tables.bestRulesetsByMean.slice(0, 10).forEach((r) => {
          rows.push(`${r.key},${r.count},${r.mean.toFixed(3)},${r.stdDev.toFixed(3)}`);
        });
        rows.push("");
      }

      // Best Casinos by Mean
      if (snapshot.tables.bestCasinosByMean.length > 0) {
        rows.push("Best Casinos by Mean");
        rows.push("Casino,Count,Mean,Std Dev");
        snapshot.tables.bestCasinosByMean.slice(0, 10).forEach((r) => {
          rows.push(`${r.key},${r.count},${r.mean.toFixed(3)},${r.stdDev.toFixed(3)}`);
        });
        rows.push("");
      }

      // Series Stats
      rows.push("Series Statistics");
      rows.push("Metric,Value");
      const stats = snapshot.series.seriesStats;
      rows.push(`Final Cumulative,${stats.final_cumulative.toFixed(2)}`);
      rows.push(`Max Drawdown,${stats.max_drawdown.toFixed(2)}`);
      rows.push(`Current Streak,${stats.current_streak}`);
      rows.push(`Peak,${stats.peak.toFixed(2)}`);

      const csv = rows.join("\n");
      const blob = new Blob([csv], { type: "text/csv" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `blackjack-snapshot-${sessionId}-${Date.now()}.csv`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
    } finally {
      setIsExporting(false);
    }
  };

  return (
    <div className="flex gap-2">
      <button
        onClick={exportJSON}
        disabled={isExporting}
        className="flex items-center gap-2 px-3 py-2 bg-blue-600 hover:bg-blue-700 disabled:bg-zinc-600 text-white text-sm rounded transition"
        title="Export snapshot as JSON"
      >
        <FiDownload size={16} />
        JSON
      </button>

      <button
        onClick={exportCSV}
        disabled={isExporting}
        className="flex items-center gap-2 px-3 py-2 bg-green-600 hover:bg-green-700 disabled:bg-zinc-600 text-white text-sm rounded transition"
        title="Export snapshot as CSV"
      >
        <FiDownload size={16} />
        CSV
      </button>
    </div>
  );
}
