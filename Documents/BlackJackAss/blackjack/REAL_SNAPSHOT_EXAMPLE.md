# Real Snapshot Example - 3 Hands

## Backend Response (GET /api/sessions/{id}/snapshot)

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
        {
          "key": "WIN",
          "count": 1,
          "probability": 0.3333
        },
        {
          "key": "LOSS",
          "count": 1,
          "probability": 0.3333
        },
        {
          "key": "PUSH",
          "count": 1,
          "probability": 0.3333
        }
      ]
    },
    "actions": {
      "total": 3,
      "frequencies": [
        {
          "key": "STAND",
          "count": 3,
          "probability": 1.0
        }
      ]
    },
    "sources": {
      "total": 3,
      "frequencies": [
        {
          "key": "manual",
          "count": 3,
          "probability": 1.0
        }
      ]
    },
    "netUnitsHistogram": [
      {
        "bucket": -1.0,
        "count": 1,
        "probability": 0.3333
      },
      {
        "bucket": 0.0,
        "count": 1,
        "probability": 0.3333
      },
      {
        "bucket": 1.0,
        "count": 1,
        "probability": 0.3333
      }
    ]
  },
  "tables": {
    "topSpots": [
      {
        "key": "12v6_vs_6",
        "count": 1,
        "probability": 0.3333
      },
      {
        "key": "16v10_vs_10",
        "count": 1,
        "probability": 0.3333
      },
      {
        "key": "20v9_vs_9",
        "count": 1,
        "probability": 0.3333
      }
    ],
    "topMistakes": [
      {
        "key": "16v10_vs_10: STAND!=HIT",
        "count": 1,
        "probability": 1.0
      }
    ],
    "worstSpotsByMean": [
      {
        "key": "16v10_vs_10",
        "count": 1,
        "mean": -1.0,
        "sum": -1.0,
        "stdDev": 0.0
      },
      {
        "key": "20v9_vs_9",
        "count": 1,
        "mean": 0.0,
        "sum": 0.0,
        "stdDev": 0.0
      },
      {
        "key": "12v6_vs_6",
        "count": 1,
        "mean": 1.0,
        "sum": 1.0,
        "stdDev": 0.0
      }
    ],
    "bestSpotsByMean": [
      {
        "key": "12v6_vs_6",
        "count": 1,
        "mean": 1.0,
        "sum": 1.0,
        "stdDev": 0.0
      },
      {
        "key": "20v9_vs_9",
        "count": 1,
        "mean": 0.0,
        "sum": 0.0,
        "stdDev": 0.0
      },
      {
        "key": "16v10_vs_10",
        "count": 1,
        "mean": -1.0,
        "sum": -1.0,
        "stdDev": 0.0
      }
    ],
    "worstRulesetsByMean": [
      {
        "key": "8D_H17_DAS_LS_3to2",
        "count": 3,
        "mean": 0.0,
        "sum": 0.0,
        "stdDev": 1.0
      }
    ],
    "bestRulesetsByMean": [
      {
        "key": "8D_H17_DAS_LS_3to2",
        "count": 3,
        "mean": 0.0,
        "sum": 0.0,
        "stdDev": 1.0
      }
    ],
    "worstCasinosByMean": [],
    "bestCasinosByMean": []
  },
  "series": {
    "cumulativeNet": [
      {
        "i": 0,
        "ts": 1000,
        "cumulative_units": 1.0,
        "streak": 1,
        "drawdown": 0.0
      },
      {
        "i": 1,
        "ts": 2000,
        "cumulative_units": 0.0,
        "streak": -1,
        "drawdown": 1.0
      },
      {
        "i": 2,
        "ts": 3000,
        "cumulative_units": 0.0,
        "streak": 0,
        "drawdown": 1.0
      }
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

## Key Observations

### KPIs (Top-level stats)
- **hands**: 3 total hands
- **netUnitsTotal**: 0.0 (broke even: +1 -1 +0)
- **netUnitsPerHand**: 0.0 (average per hand)
- **stdDevPerHand**: 1.0 (volatility)
- **avgBet**: 1.0 (average bet size)

### Distributions (Frequency tables)
Each distribution has:
- **total**: Count of all items
- **frequencies**: Array of {key, count, probability}

Example (outcomes):
- WIN: 1 hand (33.33%)
- LOSS: 1 hand (33.33%)
- PUSH: 1 hand (33.33%)

### Tables (Top N lists)
Each table is a sorted list with stats:
- **topSpots**: Most played positions (12v6, 16v10, 20v9)
- **topMistakes**: Most common strategy errors (1 mistake: 16v10 STAND when should HIT)
- **worstSpotsByMean**: Positions with worst average outcome
- **bestSpotsByMean**: Positions with best average outcome
- **worstRulesetsByMean**: Rulesets with worst average outcome
- **bestRulesetsByMean**: Rulesets with best average outcome
- **worstCasinosByMean**: Casinos with worst average outcome (empty if no casino_label)
- **bestCasinosByMean**: Casinos with best average outcome (empty if no casino_label)

### Series (Time-series data)
**cumulativeNet**: Array of {i, ts, cumulative_units, streak, drawdown}
- **i**: Index (0, 1, 2, ...)
- **ts**: Timestamp (1000, 2000, 3000)
- **cumulative_units**: Running total (+1, 0, 0)
- **streak**: Current streak (1=win, -1=loss, 0=push)
- **drawdown**: Distance from peak

**seriesStats**: Summary stats
- **final_cumulative**: 0.0 (ended at break-even)
- **max_drawdown**: 1.0 (worst drawdown was 1 unit)
- **current_streak**: 0 (last hand was a push)
- **peak**: 1.0 (highest point was +1)

---

## Frontend Rendering Examples

### StatsCards
```
Hands: 3
Net Units: 0.0
Avg/Hand: 0.0
Std Dev: 1.0
```

### HistogramChart (netUnitsHistogram)
```
Bucket  Count
-1.0    1
 0.0    1
 1.0    1
```

### OutcomeDistribution (outcomes.frequencies)
```
Outcome  Count  Probability
WIN      1      33.33%
LOSS     1      33.33%
PUSH     1      33.33%
```

### TopMistakes (topMistakes)
```
Spot              Mistake
16v10_vs_10       STAND != HIT (1 time)
```

### CumulativeNetChart (series.cumulativeNet)
```
Time  Cumulative  Streak  Drawdown
1000  +1.0        +1      0.0
2000   0.0        -1      1.0
3000   0.0         0      1.0
```

---

## TypeScript Type (Updated)

```typescript
export type AccumulatorSnapshot = {
  kpis: {
    hands: number;
    netUnitsTotal: number;
    netUnitsPerHand: number;
    stdDevPerHand: number;
    avgBet: number;
  };

  distributions: {
    outcomes: {
      total: number;
      frequencies: {
        key: string;
        count: number;
        probability: number;
      }[];
    };
    actions: {
      total: number;
      frequencies: {
        key: string;
        count: number;
        probability: number;
      }[];
    };
    sources: {
      total: number;
      frequencies: {
        key: string;
        count: number;
        probability: number;
      }[];
    };
    netUnitsHistogram: {
      bucket: number;
      count: number;
      probability: number;
    }[];
  };

  tables: {
    topSpots: { key: string; count: number; probability: number }[];
    topMistakes: { key: string; count: number; probability: number }[];
    worstSpotsByMean: { key: string; count: number; mean: number; sum: number; stdDev: number }[];
    bestSpotsByMean: { key: string; count: number; mean: number; sum: number; stdDev: number }[];
    worstRulesetsByMean: { key: string; count: number; mean: number; sum: number; stdDev: number }[];
    bestRulesetsByMean: { key: string; count: number; mean: number; sum: number; stdDev: number }[];
    worstCasinosByMean: { key: string; count: number; mean: number; sum: number; stdDev: number }[];
    bestCasinosByMean: { key: string; count: number; mean: number; sum: number; stdDev: number }[];
  };

  series: {
    cumulativeNet: {
      i: number;
      ts: number;
      cumulative_units: number;
      streak: number;
      drawdown: number;
    }[];
    seriesStats: {
      final_cumulative: number;
      max_drawdown: number;
      current_streak: number;
      peak: number;
    };
  };
};
```

---

## Summary

The snapshot is a comprehensive stats object with:
1. **KPIs** - Top-level metrics (hands, net, avg, std dev)
2. **Distributions** - Frequency tables (outcomes, actions, sources, histogram)
3. **Tables** - Top N lists sorted by various criteria
4. **Series** - Time-series data for charting

All data is ready to render directly in the UI without client-side recomputation.

