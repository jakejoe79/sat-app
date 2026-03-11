# Frontend Setup Complete - Domain Mapping & Architecture ✅

## What Was Created

### 1. Entity Types (Type-Safe Domain Mapping)
- ✅ `src/entities/Dataset.ts` - Maps to StatsSession
- ✅ `src/entities/DataPoint.ts` - Maps to HandResolvedEvent
- ✅ `src/entities/index.ts` - Barrel export

### 2. Stats Types
- ✅ `src/stats/AccumulatorSnapshot.ts` - Maps to backend snapshot()

### 3. API Client Layer (React Query)
- ✅ `src/api/queryClient.ts` - Global React Query client
- ✅ `src/api/sessions.ts` - Session management hooks
- ✅ `src/api/phase1.ts` - Phase 1 (rules, advice, simulate) hooks

### 4. Global State
- ✅ `src/store/appStore.ts` - Minimal Zustand store (activeDatasetId only)

---

## Domain Mapping (Clear & Type-Safe)

| Backend | Frontend | File | Purpose |
|---------|----------|------|---------|
| `StatsSession` | `Dataset` | `entities/Dataset.ts` | Session representation |
| `HandResolvedEvent` | `DataPoint` | `entities/DataPoint.ts` | Single hand event |
| `snapshot()` | `AccumulatorSnapshot` | `stats/AccumulatorSnapshot.ts` | Stats aggregation |
| `session_manager.list_sessions()` | `useListSessions()` | `api/sessions.ts` | List sessions query |

---

## API Client Hooks (Ready to Use)

### Sessions API
```typescript
// List sessions
const { data: datasets } = useListSessions();

// Create session
const createSession = useCreateSession();
createSession.mutate({ type: 'manual', storage: 'memory' });

// Get snapshot
const { data: snapshot } = useSnapshot(sessionId);

// Ingest event
const ingestEvent = useIngestEvent(sessionId);
ingestEvent.mutate(dataPoint);

// Delete session
const deleteSession = useDeleteSession();
deleteSession.mutate(sessionId);
```

### Phase 1 API
```typescript
// List rules
const { data: rules } = useListRules();

// Get advice
const getAdvice = useGetAdvice(sessionId);
getAdvice.mutate({ rulesId, playerCards, dealerUpcard });

// Simulate hands
const simulate = useSimulate(sessionId);
simulate.mutate({ rulesId, numHands });
```

---

## Global State (Minimal)

```typescript
import { useAppStore } from './store/appStore';

// Get active dataset ID
const { activeDatasetId } = useAppStore();

// Set active dataset ID
const { setActiveDatasetId } = useAppStore();
setActiveDatasetId(datasetId);
```

**Everything else is query-driven:**
- Sessions list: `useListSessions()`
- Snapshot: `useSnapshot(activeDatasetId)`
- Rules: `useListRules()`

---

## Build Order (Next Steps)

### Phase 1: Components (Foundation)
1. **DatasetSelector** - List/create/select sessions
   - Uses: `useListSessions()`, `useCreateSession()`, `useAppStore()`
   - Renders: Dropdown + "New Session" button

2. **StatsCards** - Display KPIs
   - Uses: `useSnapshot()`
   - Renders: Hands, Net Units, Avg/Hand, Std Dev

3. **DataInput** - Manual event ingestion
   - Uses: `useIngestEvent()`, `useListRules()`
   - Renders: Form with rulesId, dealerUpcard, userAction, outcome, netUnits

### Phase 2: Analytics
4. **HistogramChart** - Net units distribution
   - Uses: `useSnapshot()`
   - Library: Recharts (simple bar chart)

5. **ProbabilityTable** - Outcome/action distributions
   - Uses: `useSnapshot()`
   - Renders: Frequency table with percentages

6. **SimulatePanel** - Phase 1 simulation
   - Uses: `useSimulate()`, `useListRules()`
   - Renders: Rules selector + num_hands input + simulate button

### Phase 3: Layout
7. **DashboardPage** - Compose all components
   - Left: DatasetSelector, DataInput, SimulatePanel
   - Right: StatsCards, HistogramChart, ProbabilityTable

---

## Key Principles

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

## File Structure (Complete)

```
frontend/src/
├── api/
│   ├── queryClient.ts          ✅ Global React Query client
│   ├── sessions.ts             ✅ Session management hooks
│   └── phase1.ts               ✅ Phase 1 hooks
├── entities/
│   ├── Dataset.ts              ✅ Session type
│   ├── DataPoint.ts            ✅ Hand event type
│   └── index.ts                ✅ Barrel export
├── stats/
│   └── AccumulatorSnapshot.ts  ✅ Snapshot type
├── store/
│   └── appStore.ts             ✅ Zustand store
├── components/
│   └── stats/
│       ├── DatasetSelector.tsx (TODO)
│       ├── DataInput.tsx       (TODO)
│       ├── StatsCards.tsx      (TODO)
│       ├── HistogramChart.tsx  (TODO)
│       ├── ProbabilityTable.tsx (TODO)
│       └── SimulatePanel.tsx   (TODO)
├── pages/
│   └── DashboardPage.tsx       (TODO)
├── App.tsx                     (TODO - update to use DashboardPage)
└── main.tsx
```

---

## Next Concrete Steps

### Immediate (This Session)
1. ✅ Create entity types (Dataset, DataPoint, AccumulatorSnapshot)
2. ✅ Create API client layer (React Query hooks)
3. ✅ Create global state (Zustand store)
4. Create DatasetSelector component
5. Create StatsCards component
6. Test end-to-end (create session → simulate → view stats)

### Short Term
7. Create DataInput component
8. Create HistogramChart component
9. Create ProbabilityTable component
10. Create SimulatePanel component
11. Create DashboardPage layout
12. Update App.tsx to use DashboardPage

### Medium Term
13. Add error handling + loading states
14. Add responsive layout
15. Add dark mode polish
16. Add keyboard shortcuts
17. Add data export

---

## Installation & Setup

### Install Dependencies
```bash
cd frontend
npm install @tanstack/react-query zustand recharts
```

### Update main.tsx
```typescript
import React from 'react'
import ReactDOM from 'react-dom/client'
import { QueryClientProvider } from '@tanstack/react-query'
import { queryClient } from './api/queryClient'
import App from './App'
import './index.css'

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <QueryClientProvider client={queryClient}>
      <App />
    </QueryClientProvider>
  </React.StrictMode>,
)
```

### Update App.tsx
```typescript
import { DashboardPage } from './pages/DashboardPage'

function App() {
  return (
    <div className="min-h-screen bg-zinc-950 text-zinc-100">
      <header className="border-b border-zinc-800 bg-zinc-900/50 backdrop-blur-sm">
        <div className="container mx-auto px-4 py-4">
          <h1 className="text-2xl font-bold text-green-500">BlackJack</h1>
        </div>
      </header>
      <main className="container mx-auto px-4 py-8">
        <DashboardPage />
      </main>
    </div>
  )
}

export default App
```

---

## Verification Checklist

### ✅ Types
- ✅ Dataset type matches backend session structure
- ✅ DataPoint type matches backend HandResolvedEvent
- ✅ AccumulatorSnapshot type matches backend snapshot()

### ✅ API Client
- ✅ React Query setup with sensible defaults
- ✅ All session endpoints wrapped in hooks
- ✅ All Phase 1 endpoints wrapped in hooks
- ✅ Proper query invalidation on mutations

### ✅ Global State
- ✅ Minimal Zustand store (only activeDatasetId)
- ✅ Everything else query-driven
- ✅ No duplicate state

### ✅ Architecture
- ✅ Clear domain mapping (Backend → Frontend)
- ✅ Type-safe throughout
- ✅ Query-driven data flow
- ✅ Minimal global state

---

## Summary

**Frontend architecture is now clear and type-safe.**

✅ **Domain Mapping**
- Dataset ↔ StatsSession
- DataPoint ↔ HandResolvedEvent
- AccumulatorSnapshot ↔ snapshot()

✅ **API Client Layer**
- React Query hooks for all endpoints
- Proper caching + invalidation
- Type-safe throughout

✅ **Global State**
- Minimal Zustand store (activeDatasetId only)
- Everything else query-driven
- No duplicate state

✅ **Build Order**
1. DatasetSelector + StatsCards (prove end-to-end)
2. DataInput + HistogramChart
3. ProbabilityTable + SimulatePanel
4. DashboardPage layout + polish

**Ready to start building components.**

