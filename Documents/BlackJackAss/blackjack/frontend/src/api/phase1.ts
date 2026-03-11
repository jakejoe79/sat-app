import { http } from "./http";
import type { RulesPresetOut, RulesPreset } from "../entities/RulesPreset";
import type { AccumulatorSnapshot } from "../stats/AccumulatorSnapshot";

const API_BASE = "http://localhost:8000/api/phase1";

export async function listRules(): Promise<{ rules: RulesPreset[] }> {
  const res = await http<{ rules: RulesPresetOut[] }>(`${API_BASE}/rules`);
  return {
    rules: res.rules.map(({ rules_id, ...rest }) => ({
      ...rest,
      rulesId: rules_id,
    })),
  };
}

export async function simulate(
  sessionId: string,
  body: {
    rules_id: string;
    num_hands: number;
    casino_label?: string;
  }
) {
  return http<{
    success: boolean;
    hands_simulated: number;
    snapshot: AccumulatorSnapshot;
  }>(`${API_BASE}/sessions/${sessionId}/simulate`, {
    method: "POST",
    body: JSON.stringify(body),
  });
}
