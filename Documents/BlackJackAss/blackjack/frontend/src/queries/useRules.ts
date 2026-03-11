import { useQuery } from "react-query";
import { listRules } from "../api/phase1";
import { qk } from "./keys";
import type { RulesPreset } from "../entities/RulesPreset";

/**
 * List all rule presets
 */
export function useRules() {
  return useQuery<RulesPreset[]>(qk.rules, async () => {
    const res = await listRules();
    return res.rules;
  });
}
