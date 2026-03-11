/**
 * AccumulatorSnapshot represents the response from GET /api/sessions/{id}/snapshot
 * This is the exact structure returned by backend BlackjackStatsAggregator.snapshot()
 */
export type TopRow = {
  key: string;
  count: number;
  probability: number;
};

export type MeanRow = {
  key: string;
  count: number;
  mean: number;
  sum: number;
  stdDev: number;
};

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
    topSpots: {
      key: string;
      count: number;
      probability: number;
    }[];
    topMistakes: {
      key: string;
      count: number;
      probability: number;
    }[];
    worstSpotsByMean: {
      key: string;
      count: number;
      mean: number;
      sum: number;
      stdDev: number;
    }[];
    bestSpotsByMean: {
      key: string;
      count: number;
      mean: number;
      sum: number;
      stdDev: number;
    }[];
    worstRulesetsByMean: {
      key: string;
      count: number;
      mean: number;
      sum: number;
      stdDev: number;
    }[];
    bestRulesetsByMean: {
      key: string;
      count: number;
      mean: number;
      sum: number;
      stdDev: number;
    }[];
    worstCasinosByMean: {
      key: string;
      count: number;
      mean: number;
      sum: number;
      stdDev: number;
    }[];
    bestCasinosByMean: {
      key: string;
      count: number;
      mean: number;
      sum: number;
      stdDev: number;
    }[];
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
