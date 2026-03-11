# Frontend Ready to Build - Real Data Types & API Hooks ✅

## Status: READY FOR COMPONENT DEVELOPMENT

All foundation is in place. Frontend can now build components with real, type-safe data.

---

## What's Ready

### ✅ Entity Types (Type-Safe)
- `src/entities/Dataset.ts` - Session representation
- `src/entities/DataPoint.ts` - Hand event representation
- `src/stats/AccumulatorSnapshot.ts` - **UPDATED with real snapshot structure**

### ✅ API Client (React Query v3)
- `src/api/queryClient.ts` - Global React Query client
- `src/api/sessions.ts` - Session management hooks
- `src/api/phase1.ts` - Phase 1 (rules, advice, simulate) hooks

### ✅ Global State (Zustand)
- `src/store/appStore.ts` - Minimal store (activeDatasetId only)

### ✅ Real Snapshot Structure
- Verified with 3-hand test
- All types match exactly
- Ready for rendering

---

## Real Snapshot Structure (3 Hands)

```json
{
  "kpis": {
    "hands": 3,
    "netUnitsTotal": 0.0,
    "netUnitsPerHand": 0.0,
    "stdDevPerHand": 1.0,
    "avgBet": 1.0
  },
  "distributions": {
    "outcomes": {
      "total": 3,
      "frequencies": [
        { "key": "WIN", "count": 1, "probability": 0.3333 },
        { "key": "LOSS", "count": 1, "probability": 0.3333 },
        { "key": "PUSH", "count": 1, "probability": 0.3333 }
      ]
    },
    "actions": {
      "total": 3,
      "frequencies": [
        { "key": "STAND", "count": 3, "probability": 1.0 }
      ]
    },
    "sources": {
      "total": 3,
      "frequencies": [
        { "key": "manual", "count": 3, "probability": 1.0 }
      ]
    },
    "netUnitsHistogram": [
      { "bucket": -1.0, "count": 1, "probability": 0.3333 },
      { "bucket": 0.0, "count": 1, "probability": 0.3333 },
      { "bucket": 1.0, "count": 1, "probability": 0.3333 }
    ]
  },
  "tables": {
    "topSpots": [
      { "key": "12v6_vs_6", "count": 1, "probability": 0.3333 },
      { "key": "16v10_vs_10", "count": 1, "probability": 0.3333 },
      { "key": "20v9_vs_9", "count": 1, "probability": 0.3333 }
    ],
    "topMistakes": [
      { "key": "16v10_vs_10: STAND!=HIT", "count": 1, "probability": 1.0 }
    ],
    "worstSpotsByMean": [
      { "key": "16v10_vs_10", "count": 1, "mean": -1.0, "sum": -1.0, "stdDev": 0.0 },
      { "key": "20v9_vs_9", "count": 1, "mean": 0.0, "sum": 0.0, "stdDev": 0.0 },
      { "key": "12v6_vs_6", "count": 1, "mean": 1.0, "sum": 1.0, "stdDev": 0.0 }
    ],
    "bestSpotsByMean": [
      { "key": "12v6_vs_6", "count": 1, "mean": 1.0, "sum": 1.0, "stdDev": 0.0 },
      { "key": "20v9_vs_9", "count": 1, "mean": 0.0, "sum": 0.0, "stdDev": 0.0 },
      { "key": "16v10_vs_10", "count": 1, "mean": -1.0, "sum": -1.0, "stdDev": 0.0 }
    ],
    "worstRulesetsByMean": [
      { "key": "8D_H17_DAS_LS_3to2", "count": 3, "mean": 0.0, "sum": 0.0, "stdDev": 1.0 }
    ],
    "bestRulesetsByMean": [
      { "key": "8D_H17_DAS_LS_3to2", "count": 3, "mean": 0.0, "sum": 0.0, "stdDev": 1.0 }
    ],
    "worstCasinosByMean": [],
    "bestCasinosByMean": []
  },
  "series": {
    "cumulativeNet": [
      { "i": 0, "ts": 1000, "cumulative_units": 1.0, "streak": 1, "drawdown": 0.0 },
      { "i": 1, "ts": 2000, "cumulative_units": 0.0, "streak": -1, "drawdown": 1.0 },
      { "i": 2, "ts": 3000, "cumulative_units": 0.0, "streak": 0, "drawdown": 1.0 }
    ],
    "seriesStats": {
      "final_cumulative": 0.0,
      "max_drawdown": 1.0,
      "current_streak": 0,
      "peak": 1.0
    }
  }
}
```

---

## Tech Stack (Already Installed)

### Core
- React 18.2.0
- TypeScript 5.3.3
- Vite 5.0.8

### State & Data
- React Query 3.39.3 (already installed ✅)
- Zustand 4.4.7 (already installed ✅)

### UI & Styling
- Tailwind CSS 3.4.0 (already configured ✅)
- Framer Motion 10.16.16 (for animations)
- React Icons 4.12.0 (for icons)
- clsx 2.0.0 (for className utilities)
- tailwind-merge 2.1.0 (for Tailwind merging)

### Charts (Need to add)
- Recharts (recommended for simplicity)
  ```bash
  npm install recharts
  ```

---

## API Hooks Ready to Use

### Sessions API
```typescript
import { useListSessions, useCreateSession, useSnapshot, useIngestEvent, useDeleteSession } from './api/sessions';

// List sessions
const { data: datasets, isLoading } = useListSessions();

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
import { useListRules, useGetAdvice, useSimulate } from './api/phase1';

// List rules
const { data: rules } = useListRules();

// Get advice
const getAdvice = useGetAdvice(sessionId);
getAdvice.mutate({ rulesId, playerCards, dealerUpcard });

// Simulate hands
const simulate = useSimulate(sessionId);
simulate.mutate({ rulesId, numHands });
```

### Global State
```typescript
import { useAppStore } from './store/appStore';

const { activeDatasetId, setActiveDatasetId } = useAppStore();
```

---

## Component Build Order (Fastest Path)

### Phase 1: Foundation (Prove End-to-End)
1. **DatasetSelector** (10 min)
   - List sessions dropdown
   - "New Session" button
   - Delete button
   - Sets activeDatasetId

2. **StatsCards** (10 min)
   - Display KPIs from snapshot
   - Hands, Net Units, Avg/Hand, Std Dev
   - Prove data flows end-to-end

### Phase 2: Input & Analytics (30 min)
3. **DataInput** (15 min)
   - Form to log manual hands
   - Rules selector, dealer upcard, action, outcome, net units
   - Submit → ingest → refresh snapshot

4. **HistogramChart** (15 min)
   - Bar chart of netUnitsHistogram
   - Use Recharts (simple)

### Phase 3: Advanced Analytics (30 min)
5. **ProbabilityTable** (10 min)
   - Render outcomes.frequencies
   - Show count + probability

6. **TopMistakesTable** (10 min)
   - Render topMistakes
   - Show mistake + count

7. **SimulatePanel** (10 min)
   - Rules selector + num_hands input
   - Simulate button
   - Show hands_simulate