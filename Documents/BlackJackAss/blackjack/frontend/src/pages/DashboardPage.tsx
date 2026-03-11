import { useEffect, useState } from "react";
import { DatasetSelector } from "../components/stats/DatasetSelector";
import { StatsCards } from "../components/stats/StatsCards";
import { DataInput } from "../components/stats/DataInput";
import { HistogramChart } from "../components/stats/HistogramChart";
import { ProbabilityTable } from "../components/stats/ProbabilityTable";
import { TablesPanel } from "../components/stats/TablesPanel";
import { CumulativeNetSparkline } from "../components/stats/CumulativeNetSparkline";
import { SimulatePanel } from "../components/stats/SimulatePanel";
import { SnapshotExport } from "../components/stats/SnapshotExport";
import { SnapshotFilters } from "../components/stats/SnapshotFilters";
import { SessionLabel } from "../components/stats/SessionLabel";
import { useSnapshot } from "../queries/useSnapshot";
import { useSessions } from "../queries/useSessions";
import { useAppStore } from "../store/appStore";

type FilterState = {
  source?: string;
  rulesId?: string;
  casinoLabel?: string;
};

export function DashboardPage() {
  const activeId = useAppStore((s) => s.activeDatasetId);
  const setActiveId = useAppStore((s) => s.setActiveDatasetId);

  const { data: sessions, isLoading: sessionsLoading } = useSessions();
  const { data: snapshot, isLoading: snapshotLoading } = useSnapshot(
    activeId || undefined
  );

  const [sessionLabels, setSessionLabels] = useState<Record<string, string>>({});
  const [filters, setFilters] = useState<FilterState>({});

  // Auto-select first session if none selected
  useEffect(() => {
    if (!activeId && sessions?.length) {
      setActiveId(sessions[0].id);
    }
  }, [activeId, sessions, setActiveId]);

  const noSessions = !sessionsLoading && (sessions?.length ?? 0) === 0;
  const activeSession = sessions?.find((s) => s.id === activeId);

  const handleSaveLabel = (label: string) => {
    if (activeId) {
      setSessionLabels((prev) => ({
        ...prev,
        [activeId]: label,
      }));
    }
  };

  return (
    <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
      {/* Left sidebar: Controls */}
      <div className="lg:col-span-1 space-y-6">
        <DatasetSelector />

        {activeId && activeSession && (
          <>
            {/* Session label */}
            <div className="bg-zinc-800 p-4 rounded border border-zinc-700">
              <div className="text-xs font-medium text-zinc-400 mb-2">Session</div>
              <SessionLabel
                sessionId={activeId}
                label={sessionLabels[activeId]}
                onSave={handleSaveLabel}
              />
            </div>

            {/* Export buttons */}
            <div className="bg-zinc-800 p-4 rounded border border-zinc-700">
              <div className="text-xs font-medium text-zinc-400 mb-3">Export</div>
              <SnapshotExport snapshot={snapshot} sessionId={activeId} />
            </div>

            {/* Filters */}
            <div className="bg-zinc-800 p-4 rounded border border-zinc-700">
              <SnapshotFilters snapshot={snapshot} onFilterChange={setFilters} />
            </div>

            {/* Input controls */}
            <DataInput sessionId={activeId} />
            <SimulatePanel sessionId={activeId} />
          </>
        )}

        {noSessions && (
          <div className="text-sm text-zinc-300 bg-zinc-800 border border-zinc-700 rounded p-3">
            No sessions yet. Click <span className="font-medium">New Session</span> to start.
          </div>
        )}
      </div>

      {/* Main: Analytics */}
      <div className="lg:col-span-3 space-y-6">
        <StatsCards snapshot={snapshot} isLoading={snapshotLoading} />
        <CumulativeNetSparkline snapshot={snapshot} isLoading={snapshotLoading} />
        <HistogramChart snapshot={snapshot} isLoading={snapshotLoading} />
        <ProbabilityTable snapshot={snapshot} isLoading={snapshotLoading} />
        <TablesPanel snapshot={snapshot} isLoading={snapshotLoading} />
      </div>
    </div>
  );
}
