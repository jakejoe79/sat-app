# Frontend Domain Mapping - Backend ↔ UI Alignment

## Domain Mapping (Critical)

### Backend → Frontend Mapping

| Backend | Frontend | Purpose |
|---------|----------|---------|
| `StatsSession` | `Dataset` | Represents a session (manual or sim) |
| `HandResolvedEvent` | `DataPoint` | Single resolved hand |
| `snapshot()` | `AccumulatorSnapshot` | Stats aggregation (KPIs, distributions, tables) |
| `session_manager.list_sessions()` | `Dataset[]` | List of available sessions |

### Key Principle
**The dashboard should render the snapshot, not recompute stats client-side.**

---

## 1. Entity Types (Define First)

### Dataset (maps to StatsSession)

```typescript
// src/entities/Dataset.ts
export type Dataset = {
  id: string;                          // session_id (UUID)
  sessionType: "manual" | "sim";       // Type of session
  storage: "memory" | "sqlite";        // Storage backend
  createdAt: number;                   // Unix timestamp
  handCount: number;                   // Total hands in session
  label?: string;                      // Optional client-side label
};
```

**Source**: `GET /api/sessions` returns:
```json
{
  "session_id": "abc-123",
  "type": "manual",
  "storage": "memory",
  "created_at": 1234567890,
  "hands": 42
}
```

### DataPoint (maps to HandResolvedEvent)

```typescript
// src/entities/DataPoint.ts
export type DataPoint = {
  ts: number;                          // Timestamp (ms)
  rulesId: string;                     // Rule preset ID
  playerKey: string;                   // Player hand key (e.g., "12v6")
  dealerUpcard: string | number;       // Dealer upcard
  userAction: string;                  // "HIT" | "STAND" | "DOUBLE" | "SPLIT" | "SURRENDER"
  outcome: string;                     // "WIN" | "LOSS" | "PUSH" | "BJ"
  netUnits: number;                    // Profit/loss in units
  betUnits: number;                    // Bet size in units
  source: "manual" | "sim" | string;   // Where event came from
  
  // Optional fields
  recommendedAction?: string;          // Recommended action (if available)
  casinoLabel?: string;                // Casino label for tracking
  playerTotal?: number;                // Final player total
  dealerTotal?: number;                // Final dealer total
  playerBusted?: boolean;              // Did player bust?
  dealerBusted?: boolean;              // Did dealer bust?
  recommendedEv?: number;              // Recommended EV (Phase 1+)
};
```

**Source**: `POST /api/sessions/{id}/events` or `POST /api/phase1/sessions/{id}/simulate`

### AccumulatorSnapshot (maps to snapshot())

```typescript
// src/stats/AccumulatorSnapshot.ts
export type AccumulatorSnapshot = {
  kpis: {
    hands: number;                     // Total hands played
    netUnitsTotal: number;             // Total profit/loss
    netUnitsPerHand: number;           // Average profit/loss per hand
    stdDevPerHand: number;             // Standard deviation
    avgBet: number;                    // Average bet size
  };
  
  distributions: {
    outcomes: Record<string, number>;  // { "WIN": 25, "LOSS": 15, "PUSH": 2, "BJ": 3 }
    actions: Record<string, number>;   // { "HIT": 30, "STAND": 15 }
    sources: Record<string, number>;   // { "manual": 20, "sim": 25 }
    netUnitsHistogram: {
      bucket: string;                  // e.g., "[-2, -1)"
      count: number;
    }[];
  };
  
  tables: {
    topSpots: {
      spot: string;                    // e.g., "12v6"
      count: number;
    }[];
    topMistakes: {
      spot: string;
      count: number;
    }[];
    worstSpotsByMean: {
      spot: string;
      mean: number;
      count: number;
    }[];
    bestSpotsByMean: {
      spot: string;
      mean: number;
      count: number;
    }[];
    worstRulesetsByMean: {
      rulesId: string;
      mean: number;
      count: number;
    }[];
    bestRulesetsByMean: {
      rulesId: string;
      mean: number;
      count: number;
    }[];
    worstCasinosByMean: {
      casino: string;
      mean: number;
      count: number;
    }[];
    bestCasinosByMean: {
      casino: string;
      mean: number;
      count: number;
    }[];
  };
  
  series: {
    cumulativeNet: {
      t: number;                       // Timestamp
      bankroll: number;                // Cumulative net at time t
    }[];
    seriesStats: {
      min: number;
      max: number;
      mean: number;
      stdDev: number;
    };
  };
};
```

**Source**: `GET /api/sessions/{id}/snapshot`

---

## 2. API Client Layer

### Setup React Query

```typescript
// src/api/queryClient.ts
import { QueryClient } from '@tanstack/react-query';

export const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 5000,        // 5 seconds
      gcTime: 10 * 60 * 1000, // 10 minutes
    },
  },
});
```

### Sessions API

```typescript
// src/api/sessions.ts
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { Dataset, DataPoint, AccumulatorSnapshot } from '../entities';

const API_BASE = 'http://localhost:8000/api';

// List sessions
export function useListSessions() {
  return useQuery({
    queryKey: ['sessions'],
    queryFn: async () => {
      const res = await fetch(`${API_BASE}/sessions`);
      if (!res.ok) throw new Error('Failed to list sessions');
      const data = await res.json();
      return data.map((s: any) => ({
        id: s.session_id,
        sessionType: s.type,
        storage: s.storage,
        createdAt: s.created_at,
        handCount: s.hands,
      })) as Dataset[];
    },
  });
}

// Create session
export function useCreateSession() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (params: { type: 'manual' | 'sim'; storage: 'memory' | 'sqlite' }) => {
      const res = await fetch(`${API_BASE}/sessions`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(params),
      });
      if (!res.ok) throw new Error('Failed to create session');
      const data = await res.json();
      return {
        id: data.session_id,
        sessionType: data.type,
        storage: data.storage,
        createdAt: data.created_at,
        handCount: 0,
      } as Dataset;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['sessions'] });
    },
  });
}

// Get snapshot
export function useSnapshot(sessionId: string | null) {
  return useQuery({
    queryKey: ['snapshot', sessionId],
    queryFn: async () => {
      if (!sessionId) return null;
      const res = await fetch(`${API_BASE}/sessions/${sessionId}/snapshot`);
      if (!res.ok) throw new Error('Failed to get snapshot');
      return (await res.json()) as AccumulatorSnapshot;
    },
    enabled: !!sessionId,
  });
}

// Ingest event
export function useIngestEvent(sessionId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (event: DataPoint) => {
      const res = await fetch(`${API_BASE}/sessions/${sessionId}/events`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(event),
      });
      if (!res.ok) throw new Error('Failed to ingest event');
      return await res.json();
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['snapshot', sessionId] });
    },
  });
}

// Delete session
export function useDeleteSession() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (sessionId: string) => {
      const res = await fetch(`${API_BASE}/sessions/${sessionId}`, {
        method: 'DELETE',
      });
      if (!res.ok) throw new Error('Failed to delete session');
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['sessions'] });
    },
  });
}
```

### Phase 1 API

```typescript
// src/api/phase1.ts
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { AccumulatorSnapshot } from '../entities';

const API_BASE = 'http://localhost:8000/api/phase1';

export type RulesPreset = {
  rulesId: string;
  name: string;
  decks: number;
  hitSoft17: boolean;
  doubleAnyTwo: boolean;
  doubleAfterSplit: boolean;
  resplitAces: boolean;
  latesurrender: boolean;
  blackjackPayout: number;
};

// List rules
export function useListRules() {
  return useQuery({
    queryKey: ['phase1', 'rules'],
    queryFn: async () => {
      const res = await fetch(`${API_BASE}/rules`);
      if (!res.ok) throw new Error('Failed to list rules');
      const data = await res.json();
      return data.rules as RulesPreset[];
    },
  });
}

// Get advice
export function useGetAdvice(sessionId: string) {
  return useMutation({
    mutationFn: async (params: {
      rulesId: string;
      playerCards: string[];
      dealerUpcard: string;
      computeEv?: boolean;
      numTrials?: number;
    }) => {
      const res = await fetch(`${API_BASE}/sessions/${sessionId}/advice`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(params),
      });
      if (!res.ok) throw new Error('Failed to get advice');
      return await res.json();
    },
  });
}

// Simulate hands
export function useSimulate(sessionId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (params: {
      rulesId: string;
      numHands: number;
      casinoLabel?: string;
    }) => {
      const res = await fetch(`${API_BASE}/sessions/${sessionId}/simulate`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(params),
      });
      if (!res.ok) throw new Error('Failed to simulate');
      return (await res.json()) as { success: boolean; hands_simulated: number; snapshot: AccumulatorSnapshot };
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['snapshot', sessionId] });
    },
  });
}
```

---

## 3. Global State Model

### Minimal Zustand Store

```typescript
// src/store/appStore.ts
import { create } from 'zustand';

interface AppStore {
  activeDatasetId: string | null;
  setActiveDatasetId: (id: string | null) => void;
}

export const useAppStore = create<AppStore>((set) => ({
  activeDatasetId: null,
  setActiveDatasetId: (id) => set({ activeDatasetId: id }),
}));
```

**Everything else is query-driven:**
- Sessions list: `useListSessions()`
- Snapshot: `useSnapshot(activeDatasetId)`
- Rules: `useListRules()`

---

## 4. Component Architecture

### DatasetSelector

```typescript
// src/components/stats/DatasetSelector.tsx
import { useListSessions, useCreateSession, useDeleteSession } from '../../api/sessions';
import { useAppStore } from '../../store/appStore';

export function DatasetSelector() {
  const { data: datasets, isLoading } = useListSessions();
  const { activeDatasetId, setActiveDatasetId } = useAppStore();
  const createSession = useCreateSession();
  const deleteSession = useDeleteSession();

  return (
    <div className="space-y-4">
      <div>
        <label className="block text-sm font-medium mb-2">Select Dataset</label>
        <select
          value={activeDatasetId || ''}
          onChange={(e) => setActiveDatasetId(e.target.value || null)}
          className="w-full px-3 py-2 bg-zinc-800 border border-zinc-700 rounded"
        >
          <option value="">-- New Session --</option>
          {datasets?.map((d) => (
            <option key={d.id} value={d.id}>
              {d.label || d.id.slice(0, 8)} ({d.handCount} hands)
            </option>
          ))}
        </select>
      </div>

      <button
        onClick={() => createSession.mutate({ type: 'manual', storage: 'memory' })}
        className="w-full px-4 py-2 bg-green-600 hover:bg-green-700 rounded"
      >
        New Session
      </button>

      {activeDatasetId && (
        <button
          onClick={() => deleteSession.mutate(activeDatasetId)}
          className="w-full px-4 py-2 bg-red-600 hover:bg-red-700 rounded"
        >
          Delete Session
        </button>
      )}
    </div>
  );
}
```

### StatsCards

```typescript
// src/components/stats/StatsCards.tsx
import { AccumulatorSnapshot } from '../../entities';

interface StatsCardsProps {
  snapshot: AccumulatorSnapshot | null;
}

export function StatsCards({ snapshot }: StatsCardsProps) {
  if (!snapshot) return <div>No data</div>;

  const { kpis, distributions } = snapshot;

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
      <div className="text-xs text-zinc-400">{label}</div>
      <div className="text-2xl font-bold text-green-500">{value}</div>
    </div>
  );
}
```

### DataInput

```typescript
// src/components/stats/DataInput.tsx
import { useState } from 'react';
import { useIngestEvent } from '../../api/sessions';
import { useListRules } from '../../api/phase1';
import { DataPoint } from '../../entities';

interface DataInputProps {
  sessionId: string;
}

export function DataInput({ sessionId }: DataInputProps) {
  const [form, setForm] = useState({
    rulesId: '8D_H17_DAS_LS_3to2',
    dealerUpcard: '6',
    userAction: 'HIT',
    outcome: 'WIN',
    betUnits: 1,
    netUnits: 1,
  });

  const { data: rules } = useListRules();
  const ingestEvent = useIngestEvent(sessionId);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const event: DataPoint = {
      ts: Date.now(),
      rulesId: form.rulesId,
      playerKey: '12v6', // TODO: derive from form
      dealerUpcard: form.dealerUpcard,
      userAction: form.userAction,
      outcome: form.outcome,
      netUnits: form.netUnits,
      betUnits: form.betUnits,
      source: 'manual',
    };
    ingestEvent.mutate(event);
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-4 bg-zinc-800 p-4 rounded">
      <div>
        <label className="block text-sm font-medium mb-1">Rules</label>
        <select
          value={form.rulesId}
          onChange={(e) => setForm({ ...form, rulesId: e.target.value })}
          className="w-full px-3 py-2 bg-zinc-700 border border-zinc-600 rounded"
        >
          {rules?.map((r) => (
            <option key={r.rulesId} value={r.rulesId}>
              {r.name}
            </option>
          ))}
        </select>
      </div>

      <div className="grid grid-cols-2 gap-4">
        <div>
          <label className="block text-sm font-medium mb-1">Dealer Upcard</label>
          <input
            type="text"
            value={form.dealerUpcard}
            onChange={(e) => setForm({ ...form, dealerUpcard: e.target.value })}
            className="w-full px-3 py-2 bg-zinc-700 border border-zinc-600 rounded"
          />
        </div>
        <div>
          <label className="block text-sm font-medium mb-1">Action</label>
          <select
            value={form.userAction}
            onChange={(e) => setForm({ ...form, userAction: e.target.value })}
            className="w-full px-3 py-2 bg-zinc-700 border border-zinc-600 rounded"
          >
            <option>HIT</option>
            <option>STAND</option>
          </select>
        </div>
      </div>

      <div className="grid grid-cols-2 gap-4">
        <div>
          <label className="block text-sm font-medium mb-1">Outcome</label>
          <select
            value={form.outcome}
            onChange={(e) => setForm({ ...form, outcome: e.target.value })}
            className="w-full px-3 py-2 bg-zinc-700 border border-zinc-600 rounded"
          >
            <option>WIN</option>
            <option>LOSS</option>
            <option>PUSH</option>
            <option>BJ</option>
          </select>
        </div>
        <div>
          <label className="block text-sm font-medium mb-1">Net Units</label>
          <input
            type="number"
            step="0.1"
            value={form.netUnits}
            onChange={(e) => setForm({ ...form, netUnits: parseFloat(e.target.value) })}
            className="w-full px-3 py-2 bg-zinc-700 border border-zinc-600 rounded"
          />
        </div>
      </div>

      <button
        type="submit"
        className="w-full px-4 py-2 bg-blue-600 hover:bg-blue-700 rounded"
      >
        Log Hand
      </button>
    </form>
  );
}
```

### HistogramChart

```typescript
// src/components/stats/HistogramChart.tsx
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts';
import { AccumulatorSnapshot } from '../../entities';

interface HistogramChartProps {
  snapshot: AccumulatorSnapshot | null;
}

export function HistogramChart({ snapshot }: HistogramChartProps) {
  if (!snapshot?.distributions.netUnitsHistogram) return <div>No data</div>;

  const data = snapshot.distributions.netUnitsHistogram.map((h) => ({
    bucket: h.bucket,
    count: h.count,
  }));

  return (
    <ResponsiveContainer width="100%" height={300}>
      <BarChart data={data}>
        <CartesianGrid strokeDasharray="3 3" />
        <XAxis dataKey="bucket" />
        <YAxis />
        <Tooltip />
        <Bar dataKey="count" fill="#22c55e" />
      </BarChart>
    </ResponsiveContainer>
  );
}
```

### SimulatePanel

```typescript
// src/components/stats/SimulatePanel.tsx
import { useState } from 'react';
import { useSimulate } from '../../api/phase1';
import { useListRules } from '../../api/phase1';

interface SimulatePanelProps {
  sessionId: string;
}

export function SimulatePanel({ sessionId }: SimulatePanelProps) {
  const [numHands, setNumHands] = useState(100);
  const [rulesId, setRulesId] = useState('8D_H17_DAS_LS_3to2');

  const { data: rules } = useListRules();
  const simulate = useSimulate(sessionId);

  const handleSimulate = () => {
    simulate.mutate({ rulesId, numHands });
  };

  return (
    <div className="space-y-4 bg-zinc-800 p-4 rounded">
      <h3 className="text-lg font-bold">Simulate Hands</h3>

      <div>
        <label className="block text-sm font-medium mb-1">Rules</label>
        <select
          value={rulesId}
          onChange={(e) => setRulesId(e.target.value)}
          className="w-full px-3 py-2 bg-zinc-700 border border-zinc-600 rounded"
        >
          {rules?.map((r) => (
            <option key={r.rulesId} value={r.rulesId}>
              {r.name}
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
          className="w-full px-3 py-2 bg-zinc-700 border border-zinc-600 rounded"
        />
      </div>

      <button
        onClick={handleSimulate}
        disabled={simulate.isPending}
        className="w-full px-4 py-2 bg-purple-600 hover:bg-purple-700 rounded disabled:opacity-50"
      >
        {simulate.isPending ? 'Simulating...' : `Simulate ${numHands} Hands`}
      </button>

      {simulate.isSuccess && (
        <div className="text-green-500 text-sm">
          ✓ Simulated {simulate.data?.hands_simulated} hands
        </div>
      )}
    </div>
  );
}
```

---

## 5. Dashboard Page

```typescript
// src/pages/DashboardPage.tsx
import { DatasetSelector } from '../components/stats/DatasetSelector';
import { StatsCards } from '../components/stats/StatsCards';
import { DataInput } from '../components/stats/DataInput';
import { HistogramChart } from '../components/stats/HistogramChart';
import { SimulatePanel } from '../components/stats/SimulatePanel';
import { useSnapshot } from '../api/sessions';
import { useAppStore } from '../store/appStore';

export function DashboardPage() {
  const { activeDatasetId } = useAppStore();
  const { data: snapshot } = useSnapshot(activeDatasetId);

  return (
    <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
      {/* Left sidebar: Controls */}
      <div className="lg:col-span-1 space-y-6">
        <DatasetSelector />
        {activeDatasetId && (
          <>
            <DataInput sessionId={activeDatasetId} />
            <SimulatePanel sessionId={activeDatasetId} />
          </>
        )}
      </div>

      {/* Main: Analytics */}
      <div className="lg:col-span-3 space-y-6">
        <StatsCards snapshot={snapshot} />
        <HistogramChart snapshot={snapshot} />
      </div>
    </div>
  );
}
```

---

## 6. Build Order (Fastest Path)

### Phase 1: Foundation
1. ✅ Entity types (Dataset, DataPoint, AccumulatorSnapshot)
2. ✅ React Query setup + queryClient
3. ✅ API client (sessions.ts, phase1.ts)
4. ✅ Zustand store (activeDatasetId)

### Phase 2: Core UI
5. DatasetSelector (list/create/select)
6. StatsCards (prove end-to-end with snapshot)
7. DataInput (manual ingest + refresh)

### Phase 3: Analytics
8. HistogramChart (Recharts)
9. ProbabilityTable (distributions)
10. SimulatePanel (Phase 1)

### Phase 4: Polish
11. Error handling + loading states
12. Responsive layout
13. Dark mode (already in Tailwind)

---

## 7. Key Principles

### ✅ DO
- Render snapshot directly (don't recompute stats)
- Use React Query for caching + invalidation
- Keep global state minimal (only activeDatasetId)
- Type everything (Dataset, DataPoint, AccumulatorSnapshot)
- Query-drive everything else (sessions, snapshot, rules)

### ❌ DON'T
- Reimplement stats aggregation in frontend
- Create multiple session managers
- Fetch data without React Query
- Store snapshot in global state
- Guess at snapshot structure (copy from backend)

---

## 8. File Structure

```
frontend/src/
├── api/
│   ├── queryClient.ts
│   ├── sessions.ts
│   └── phase1.ts
├── entities/
│   ├── Dataset.ts
│   ├── DataPoint.ts
│   └── index.ts
├── stats/
│   └── AccumulatorSnapshot.ts
├── store/
│   └── appStore.ts
├── components/
│   └── stats/
│       ├── DatasetSelector.tsx
│       ├── DataInput.tsx
│       ├── StatsCards.tsx
│       ├── HistogramChart.tsx
│       ├── ProbabilityTable.tsx
│       └── SimulatePanel.tsx
├── pages/
│   └── DashboardPage.tsx
├── App.tsx
└── main.tsx
```

---

## Summary

**Frontend domain mapping is now clear:**
- Dataset ↔ StatsSession
- DataPoint ↔ HandResolvedEvent
- AccumulatorSnapshot ↔ snapshot()

**Build order prioritizes end-to-end:**
1. Types + API client
2. DatasetSelector + StatsCards (prove it works)
3. DataInput + HistogramChart
4. SimulatePanel + polish

**Key principle**: Render snapshot, don't recompute stats.

