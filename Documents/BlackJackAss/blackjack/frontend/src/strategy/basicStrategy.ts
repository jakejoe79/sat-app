/**
 * Basic Strategy Engine - Mathematically optimal play without counting
 * Reduces house edge to ~0.5%
 */

import { Action, Hand, Card, StrategyDecision, GameState } from './types';

export class BasicStrategy {
  // Hard totals lookup: "playerTotal-dealerUpcard" -> action
  private hardTotals: Map<string, Action> = new Map([
    // 5-8: Always hit
    ['5-2', 'hit'], ['5-3', 'hit'], ['5-4', 'hit'], ['5-5', 'hit'], ['5-6', 'hit'],
    ['5-7', 'hit'], ['5-8', 'hit'], ['5-9', 'hit'], ['5-10', 'hit'], ['5-A', 'hit'],
    ['6-2', 'hit'], ['6-3', 'hit'], ['6-4', 'hit'], ['6-5', 'hit'], ['6-6', 'hit'],
    ['6-7', 'hit'], ['6-8', 'hit'], ['6-9', 'hit'], ['6-10', 'hit'], ['6-A', 'hit'],
    ['7-2', 'hit'], ['7-3', 'hit'], ['7-4', 'hit'], ['7-5', 'hit'], ['7-6', 'hit'],
    ['7-7', 'hit'], ['7-8', 'hit'], ['7-9', 'hit'], ['7-10', 'hit'], ['7-A', 'hit'],
    ['8-2', 'hit'], ['8-3', 'hit'], ['8-4', 'hit'], ['8-5', 'hit'], ['8-6', 'hit'],
    ['8-7', 'hit'], ['8-8', 'hit'], ['8-9', 'hit'], ['8-10', 'hit'], ['8-A', 'hit'],

    // 9: Double on 2-6, hit on 7+
    ['9-2', 'double'], ['9-3', 'double'], ['9-4', 'double'], ['9-5', 'double'], ['9-6', 'double'],
    ['9-7', 'hit'], ['9-8', 'hit'], ['9-9', 'hit'], ['9-10', 'hit'], ['9-A', 'hit'],

    // 10: Double on 2-9, hit on 10-A
    ['10-2', 'double'], ['10-3', 'double'], ['10-4', 'double'], ['10-5', 'double'], ['10-6', 'double'],
    ['10-7', 'double'], ['10-8', 'double'], ['10-9', 'double'], ['10-10', 'hit'], ['10-A', 'hit'],

    // 11: Always double
    ['11-2', 'double'], ['11-3', 'double'], ['11-4', 'double'], ['11-5', 'double'], ['11-6', 'double'],
    ['11-7', 'double'], ['11-8', 'double'], ['11-9', 'double'], ['11-10', 'double'], ['11-A', 'double'],

    // 12: Stand on 4-6, hit on 2-3, 7+
    ['12-2', 'hit'], ['12-3', 'hit'], ['12-4', 'stand'], ['12-5', 'stand'], ['12-6', 'stand'],
    ['12-7', 'hit'], ['12-8', 'hit'], ['12-9', 'hit'], ['12-10', 'hit'], ['12-A', 'hit'],

    // 13-16: Stand on 2-6, hit on 7+
    ['13-2', 'stand'], ['13-3', 'stand'], ['13-4', 'stand'], ['13-5', 'stand'], ['13-6', 'stand'],
    ['13-7', 'hit'], ['13-8', 'hit'], ['13-9', 'hit'], ['13-10', 'hit'], ['13-A', 'hit'],
    ['14-2', 'stand'], ['14-3', 'stand'], ['14-4', 'stand'], ['14-5', 'stand'], ['14-6', 'stand'],
    ['14-7', 'hit'], ['14-8', 'hit'], ['14-9', 'hit'], ['14-10', 'hit'], ['14-A', 'hit'],
    ['15-2', 'stand'], ['15-3', 'stand'], ['15-4', 'stand'], ['15-5', 'stand'], ['15-6', 'stand'],
    ['15-7', 'hit'], ['15-8', 'hit'], ['15-9', 'hit'], ['15-10', 'surrender'], ['15-A', 'hit'],
    ['16-2', 'stand'], ['16-3', 'stand'], ['16-4', 'stand'], ['16-5', 'stand'], ['16-6', 'stand'],
    ['16-7', 'hit'], ['16-8', 'hit'], ['16-9', 'surrender'], ['16-10', 'surrender'], ['16-A', 'surrender'],

    // 17+: Always stand
    ['17-2', 'stand'], ['17-3', 'stand'], ['17-4', 'stand'], ['17-5', 'stand'], ['17-6', 'stand'],
    ['17-7', 'stand'], ['17-8', 'stand'], ['17-9', 'stand'], ['17-10', 'stand'], ['17-A', 'stand'],
    ['18-2', 'stand'], ['18-3', 'stand'], ['18-4', 'stand'], ['18-5', 'stand'], ['18-6', 'stand'],
    ['18-7', 'stand'], ['18-8', 'stand'], ['18-9', 'stand'], ['18-10', 'stand'], ['18-A', 'stand'],
    ['19-2', 'stand'], ['19-3', 'stand'], ['19-4', 'stand'], ['19-5', 'stand'], ['19-6', 'stand'],
    ['19-7', 'stand'], ['19-8', 'stand'], ['19-9', 'stand'], ['19-10', 'stand'], ['19-A', 'stand'],
    ['20-2', 'stand'], ['20-3', 'stand'], ['20-4', 'stand'], ['20-5', 'stand'], ['20-6', 'stand'],
    ['20-7', 'stand'], ['20-8', 'stand'], ['20-9', 'stand'], ['20-10', 'stand'], ['20-A', 'stand'],
    ['21-2', 'stand'], ['21-3', 'stand'], ['21-4', 'stand'], ['21-5', 'stand'], ['21-6', 'stand'],
    ['21-7', 'stand'], ['21-8', 'stand'], ['21-9', 'stand'], ['21-10', 'stand'], ['21-A', 'stand'],
  ]);

  // Soft totals lookup: "S{playerTotal}-dealerUpcard" -> action (S prefix to avoid collision with hard totals)
  private softTotals: Map<string, Action> = new Map([
    // A,2 (soft 13)
    ['S13-2', 'hit'], ['S13-3', 'double'], ['S13-4', 'double'], ['S13-5', 'double'], ['S13-6', 'double'],
    ['S13-7', 'hit'], ['S13-8', 'hit'], ['S13-9', 'hit'], ['S13-10', 'hit'], ['S13-A', 'hit'],

    // A,3 (soft 14)
    ['S14-2', 'hit'], ['S14-3', 'double'], ['S14-4', 'double'], ['S14-5', 'double'], ['S14-6', 'double'],
    ['S14-7', 'hit'], ['S14-8', 'hit'], ['S14-9', 'hit'], ['S14-10', 'hit'], ['S14-A', 'hit'],

    // A,4 (soft 15)
    ['S15-2', 'hit'], ['S15-3', 'double'], ['S15-4', 'double'], ['S15-5', 'double'], ['S15-6', 'double'],
    ['S15-7', 'hit'], ['S15-8', 'hit'], ['S15-9', 'hit'], ['S15-10', 'hit'], ['S15-A', 'hit'],

    // A,5 (soft 16)
    ['S16-2', 'hit'], ['S16-3', 'double'], ['S16-4', 'double'], ['S16-5', 'double'], ['S16-6', 'double'],
    ['S16-7', 'hit'], ['S16-8', 'hit'], ['S16-9', 'hit'], ['S16-10', 'hit'], ['S16-A', 'hit'],

    // A,6 (soft 17)
    ['S17-2', 'double'], ['S17-3', 'double'], ['S17-4', 'double'], ['S17-5', 'double'], ['S17-6', 'double'],
    ['S17-7', 'hit'], ['S17-8', 'hit'], ['S17-9', 'hit'], ['S17-10', 'hit'], ['S17-A', 'hit'],

    // A,7 (soft 18)
    ['S18-2', 'stand'], ['S18-3', 'double'], ['S18-4', 'double'], ['S18-5', 'double'], ['S18-6', 'double'],
    ['S18-7', 'stand'], ['S18-8', 'stand'], ['S18-9', 'hit'], ['S18-10', 'hit'], ['S18-A', 'hit'],

    // A,8 (soft 19) and A,9 (soft 20) and A,10 (soft 21): Always stand
    ['S19-2', 'stand'], ['S19-3', 'stand'], ['S19-4', 'stand'], ['S19-5', 'stand'], ['S19-6', 'stand'],
    ['S19-7', 'stand'], ['S19-8', 'stand'], ['S19-9', 'stand'], ['S19-10', 'stand'], ['S19-A', 'stand'],
    ['S20-2', 'stand'], ['S20-3', 'stand'], ['S20-4', 'stand'], ['S20-5', 'stand'], ['S20-6', 'stand'],
    ['S20-7', 'stand'], ['S20-8', 'stand'], ['S20-9', 'stand'], ['S20-10', 'stand'], ['S20-A', 'stand'],
    ['S21-2', 'stand'], ['S21-3', 'stand'], ['S21-4', 'stand'], ['S21-5', 'stand'], ['S21-6', 'stand'],
    ['S21-7', 'stand'], ['S21-8', 'stand'], ['S21-9', 'stand'], ['S21-10', 'stand'], ['S21-A', 'stand'],
  ]);

  // Pairs lookup: "pairValue-dealerUpcard" -> action
  private pairs: Map<string, Action> = new Map([
    // A,A: Always split
    ['A-2', 'split'], ['A-3', 'split'], ['A-4', 'split'], ['A-5', 'split'], ['A-6', 'split'],
    ['A-7', 'split'], ['A-8', 'split'], ['A-9', 'split'], ['A-10', 'split'], ['A-A', 'split'],

    // 2,2: Split on 3-7, hit on 2, 8+
    ['2-2', 'hit'], ['2-3', 'split'], ['2-4', 'split'], ['2-5', 'split'], ['2-6', 'split'],
    ['2-7', 'split'], ['2-8', 'hit'], ['2-9', 'hit'], ['2-10', 'hit'], ['2-A', 'hit'],

    // 3,3: Split on 4-7, hit on 2-3, 8+
    ['3-2', 'hit'], ['3-3', 'hit'], ['3-4', 'split'], ['3-5', 'split'], ['3-6', 'split'],
    ['3-7', 'split'], ['3-8', 'hit'], ['3-9', 'hit'], ['3-10', 'hit'], ['3-A', 'hit'],

    // 4,4: Split on 5-6, hit on others
    ['4-2', 'hit'], ['4-3', 'hit'], ['4-4', 'hit'], ['4-5', 'split'], ['4-6', 'split'],
    ['4-7', 'hit'], ['4-8', 'hit'], ['4-9', 'hit'], ['4-10', 'hit'], ['4-A', 'hit'],

    // 5,5: Always double (never split)
    ['5-2', 'double'], ['5-3', 'double'], ['5-4', 'double'], ['5-5', 'double'], ['5-6', 'double'],
    ['5-7', 'double'], ['5-8', 'double'], ['5-9', 'double'], ['5-10', 'double'], ['5-A', 'double'],

    // 6,6: Split on 2-6, hit on 7+
    ['6-2', 'split'], ['6-3', 'split'], ['6-4', 'split'], ['6-5', 'split'], ['6-6', 'split'],
    ['6-7', 'hit'], ['6-8', 'hit'], ['6-9', 'hit'], ['6-10', 'hit'], ['6-A', 'hit'],

    // 7,7: Split on 2-7, hit on 8+
    ['7-2', 'split'], ['7-3', 'split'], ['7-4', 'split'], ['7-5', 'split'], ['7-6', 'split'],
    ['7-7', 'split'], ['7-8', 'hit'], ['7-9', 'hit'], ['7-10', 'hit'], ['7-A', 'hit'],

    // 8,8: Always split
    ['8-2', 'split'], ['8-3', 'split'], ['8-4', 'split'], ['8-5', 'split'], ['8-6', 'split'],
    ['8-7', 'split'], ['8-8', 'split'], ['8-9', 'split'], ['8-10', 'split'], ['8-A', 'split'],

    // 9,9: Split on 2-6, 8-9; stand on 7, 10, A
    ['9-2', 'split'], ['9-3', 'split'], ['9-4', 'split'], ['9-5', 'split'], ['9-6', 'split'],
    ['9-7', 'stand'], ['9-8', 'split'], ['9-9', 'split'], ['9-10', 'stand'], ['9-A', 'stand'],

    // 10,10: Never split (always stand)
    ['10-2', 'stand'], ['10-3', 'stand'], ['10-4', 'stand'], ['10-5', 'stand'], ['10-6', 'stand'],
    ['10-7', 'stand'], ['10-8', 'stand'], ['10-9', 'stand'], ['10-10', 'stand'], ['10-A', 'stand'],
  ]);

  getDecision(state: GameState): StrategyDecision {
    // Use rules directly from state (don't create defaults)
    const { playerHand, dealerUpcard, rules } = state;

    // Defensive pair detection: check isPair flag or infer from cards
    const isPair = playerHand.isPair ?? (playerHand.cards?.length === 2 &&
                   playerHand.cards[0].rank === playerHand.cards[1].rank);

    // 1. Check pairs/splits first (highest priority)
    if (isPair) {
      return this.getSplitDecision(playerHand, dealerUpcard);
    }

    // 2. Check soft totals (before hard totals)
    if (playerHand.isSoft) {
      return this.getSoftDecision(playerHand, dealerUpcard);
    }

    // 3. Check surrender (if allowed and not already handled by pairs/soft)
    if (rules?.canSurrender && this.shouldSurrender(playerHand, dealerUpcard)) {
      return {
        action: 'surrender',
        confidence: 0.95,
        explanation: `Surrender ${playerHand.hardTotal} vs dealer ${dealerUpcard.rank} saves 50% of bet`,
        isDeviation: false,
      };
    }

    // 4. Hard totals (pass canSurrender flag so it knows whether to return surrender or hit)
    return this.getHardDecision(playerHand, dealerUpcard, rules?.canSurrender ?? false);
  }

  private shouldSurrender(hand: Hand, dealer: Card): boolean {
    const key = `${hand.hardTotal}-${dealer.rank}`;
    return this.hardTotals.get(key) === 'surrender';
  }

  private getSplitDecision(hand: Hand, dealer: Card): StrategyDecision {
    const pairValue = hand.cards[0].rank === '10' ? '10' : hand.cards[0].rank;
    const key = `${pairValue}-${dealer.rank}`;
    const action = this.pairs.get(key) || 'hit';

    return {
      action,
      confidence: 0.98,
      explanation: this.generatePairExplanation(pairValue, dealer.rank, action),
      isDeviation: false,
    };
  }

  private getSoftDecision(hand: Hand, dealer: Card): StrategyDecision {
    const softTotal = hand.softTotal || hand.hardTotal;
    const key = `S${softTotal}-${dealer.rank}`;
    const action = this.softTotals.get(key) || 'hit';

    return {
      action,
      confidence: 0.97,
      explanation: this.generateSoftExplanation(softTotal, dealer.rank, action),
      isDeviation: false,
    };
  }

  private getHardDecision(hand: Hand, dealer: Card, canSurrender: boolean = true): StrategyDecision {
    const key = `${hand.hardTotal}-${dealer.rank}`;
    let action = this.hardTotals.get(key) || this.calculateDefault(hand, dealer);
    
    // If the strategy table says to surrender but surrender is not allowed, hit instead
    if (action === 'surrender' && !canSurrender) {
      action = 'hit';
    }

    return {
      action,
      confidence: 0.98,
      explanation: this.generateHardExplanation(hand.hardTotal, dealer.rank, action),
      isDeviation: false,
    };
  }

  private calculateDefault(hand: Hand, dealer: Card): Action {
    // Parse dealer card to integer for proper comparison
    const dealerValue = dealer.rank === 'A' ? 11 : dealer.rank === '10' ? 10 : parseInt(dealer.rank, 10);
    
    // Default logic if not in table
    if (hand.hardTotal >= 17) return 'stand';
    if (hand.hardTotal <= 11) return 'hit';
    if (hand.hardTotal === 12) return dealerValue >= 7 ? 'hit' : 'stand';
    return dealerValue >= 7 ? 'hit' : 'stand';
  }

  private generateHardExplanation(total: number, dealerRank: string, action: Action): string {
    const dealerValue = dealerRank === 'A' ? 11 : dealerRank === '10' ? 10 : parseInt(dealerRank);

    switch (action) {
      case 'hit':
        return `Hit hard ${total} vs dealer ${dealerRank}. Dealer's ${dealerValue} is strong.`;
      case 'stand':
        return `Stand hard ${total} vs dealer ${dealerRank}. Avoid busting.`;
      case 'double':
        return `Double hard ${total} vs dealer ${dealerRank}. Favorable odds.`;
      case 'surrender':
        return `Surrender hard ${total} vs dealer ${dealerRank}. Minimize losses.`;
      default:
        return '';
    }
  }

  private generateSoftExplanation(total: number, dealerRank: string, action: Action): string {
    switch (action) {
      case 'hit':
        return `Hit soft ${total} vs dealer ${dealerRank}. Can't bust.`;
      case 'stand':
        return `Stand soft ${total} vs dealer ${dealerRank}. Strong hand.`;
      case 'double':
        return `Double soft ${total} vs dealer ${dealerRank}. Excellent opportunity.`;
      default:
        return '';
    }
  }

  private generatePairExplanation(pair: string, dealerRank: string, action: Action): string {
    switch (action) {
      case 'split':
        return `Split ${pair}s vs dealer ${dealerRank}. Better odds with two hands.`;
      case 'hit':
        return `Hit ${pair}s vs dealer ${dealerRank}. Don't split.`;
      case 'stand':
        return `Stand ${pair}s vs dealer ${dealerRank}. Strong hand.`;
      case 'double':
        return `Double ${pair}s vs dealer ${dealerRank}. Treat as ${parseInt(pair) * 2}.`;
      default:
        return '';
    }
  }
}
