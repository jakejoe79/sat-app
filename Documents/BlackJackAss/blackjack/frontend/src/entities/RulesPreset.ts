/**
 * RulesPreset types for Phase 1 rule presets
 * Backend returns snake_case (RulesPresetOut)
 * UI uses camelCase (RulesPreset)
 */

export type RulesPresetOut = {
  rules_id: string;
  num_decks: number;
  dealer_hits_soft_17: boolean;
  double_after_split: boolean;
  blackjack_payout: number;
  shoe_model: string;
  surrender_type: string;
  double_any_two: boolean;
  max_split_hands: number;
  resplit_aces: boolean;
  hit_split_aces: boolean;
  dealer_peeks_for_blackjack: boolean;
};

export type RulesPreset = Omit<RulesPresetOut, "rules_id"> & {
  rulesId: string;
};
