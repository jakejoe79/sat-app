import { useState } from "react";
import { FiFilter, FiX } from "react-icons/fi";
import type { AccumulatorSnapshot } from "../../stats/AccumulatorSnapshot";

type FilterState = {
  source?: string;
  rulesId?: string;
  casinoLabel?: string;
};

type Props = {
  snapshot: AccumulatorSnapshot | undefined;
  onFilterChange: (filters: FilterState) => void;
};

export function SnapshotFilters({ snapshot, onFilterChange }: Props) {
  const [isOpen, setIsOpen] = useState(false);
  const [filters, setFilters] = useState<FilterState>({});

  if (!snapshot) {
    return null;
  }

  // Extract unique values from distributions
  const sources = snapshot.distributions.sources.frequencies.map((f) => f.key);
  const rulesIds = snapshot.tables.bestRulesetsByMean.map((r) => r.key);
  const casinos = snapshot.tables.bestCasinosByMean.map((r) => r.key);

  const handleFilterChange = (key: keyof FilterState, value: string | undefined) => {
    const newFilters = { ...filters, [key]: value };
    if (!value) {
      delete newFilters[key];
    }
    setFilters(newFilters);
    onFilterChange(newFilters);
  };

  const hasActiveFilters = Object.keys(filters).length > 0;

  return (
    <div className="relative">
      <button
        onClick={() => setIsOpen(!isOpen)}
        className={`flex items-center gap-2 px-3 py-2 rounded text-sm transition ${
          hasActiveFilters
            ? "bg-blue-600 text-white hover:bg-blue-700"
            : "bg-zinc-700 text-zinc-300 hover:bg-zinc-600"
        }`}
      >
        <FiFilter size={16} />
        Filters
        {hasActiveFilters && (
          <span className="ml-1 px-2 py-0.5 bg-blue-500 rounded-full text-xs">
            {Object.keys(filters).length}
          </span>
        )}
      </button>

      {isOpen && (
        <div className="absolute top-full right-0 mt-2 bg-zinc-800 border border-zinc-700 rounded shadow-lg z-10 min-w-64 p-4 space-y-4">
          {/* Source filter */}
          {sources.length > 0 && (
            <div>
              <label className="block text-xs font-medium text-zinc-300 mb-2">
                Source
              </label>
              <select
                value={filters.source || ""}
                onChange={(e) => handleFilterChange("source", e.target.value || undefined)}
                className="w-full px-2 py-1 bg-zinc-700 text-white text-sm rounded border border-zinc-600 focus:border-blue-500 focus:outline-none"
              >
                <option value="">All sources</option>
                {sources.map((s) => (
                  <option key={s} value={s}>
                    {s}
                  </option>
                ))}
              </select>
            </div>
          )}

          {/* Rules ID filter */}
          {rulesIds.length > 0 && (
            <div>
              <label className="block text-xs font-medium text-zinc-300 mb-2">
                Ruleset
              </label>
              <select
                value={filters.rulesId || ""}
                onChange={(e) => handleFilterChange("rulesId", e.target.value || undefined)}
                className="w-full px-2 py-1 bg-zinc-700 text-white text-sm rounded border border-zinc-600 focus:border-blue-500 focus:outline-none"
              >
                <option value="">All rulesets</option>
                {rulesIds.map((r) => (
                  <option key={r} value={r}>
                    {r}
                  </option>
                ))}
              </select>
            </div>
          )}

          {/* Casino label filter */}
          {casinos.length > 0 && (
            <div>
              <label className="block text-xs font-medium text-zinc-300 mb-2">
                Casino
              </label>
              <select
                value={filters.casinoLabel || ""}
                onChange={(e) => handleFilterChange("casinoLabel", e.target.value || undefined)}
                className="w-full px-2 py-1 bg-zinc-700 text-white text-sm rounded border border-zinc-600 focus:border-blue-500 focus:outline-none"
              >
                <option value="">All casinos</option>
                {casinos.map((c) => (
                  <option key={c} value={c}>
                    {c}
                  </option>
                ))}
              </select>
            </div>
          )}

          {/* Clear filters button */}
          {hasActiveFilters && (
            <button
              onClick={() => {
                setFilters({});
                onFilterChange({});
              }}
              className="w-full flex items-center justify-center gap-2 px-3 py-2 bg-red-600 hover:bg-red-700 text-white text-sm rounded transition"
            >
              <FiX size={16} />
              Clear Filters
            </button>
          )}

          {/* Close button */}
          <button
            onClick={() => setIsOpen(false)}
            className="w-full px-3 py-2 bg-zinc-700 hover:bg-zinc-600 text-zinc-300 text-sm rounded transition"
          >
            Done
          </button>
        </div>
      )}
    </div>
  );
}
