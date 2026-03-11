// MultiHandTable.tsx - Main 3-hand blackjack interface
import React, { useState, useCallback } from 'react';
import { Card } from './Card';
import { ActionButton } from './ActionButton';
import { SplitHandsUI } from './SplitHandsUI';
import { InsurancePanel } from './InsurancePanel';
import { SurrenderButton } from './SurrenderButton';
import './MultiHandTable.css';

interface Hand {
  id: number;
  cards: string[];
  bet: number;
  action?: 'hit' | 'stand' | 'split' | 'double' | 'surrender';
  result?: 'win' | 'loss' | 'push';
  payout?: number;
  total?: number | number[];
  advice?: string;
  splitAnalysis?: { ev: number; correct: boolean };
  isSplit?: boolean;
  splitDepth?: number;
  actionHistory?: string[];
  insuranceTaken?: boolean;
  insuranceAmount?: number;
  surrendered?: boolean;
}

interface DealerResult {
  upcard: string;
  holeCard?: string;
  finalHand?: string[];
  total?: number;
  busted?: boolean;
}

interface SessionKPIs {
  totalBet: number;
  totalPayout: number;
  netProfit: number;
  correctDecisions: number;
  accuracy: number;
}

export const MultiHandTable: React.FC = () => {
  const [sessionId, setSessionId] = useState<string>('');
  const [dealerCard, setDealerCard] = useState<string>('10');
  const [hands, setHands] = useState<Hand[]>([
    { id: 1, cards: ['A', '7'], bet: 10, splitDepth: 0 },
    { id: 2, cards: ['9', '9'], bet: 10, splitDepth: 0 },
    { id: 3, cards: ['10', '6'], bet: 10, splitDepth: 0 }
  ]);
  const [splitHands, setSplitHands] = useState<Hand[]>([]);
  const [currentHandIndex, setCurrentHandIndex] = useState<number>(0);
  const [dealerResult, setDealerResult] = useState<DealerResult | null>(null);
  const [kpis, setKpis] = useState<SessionKPIs | null>(null);
  const [phase, setPhase] = useState<'deal' | 'action' | 'resolve'>('deal');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [showInsurance, setShowInsurance] = useState(false);
  const [insuranceHandId, setInsuranceHandId] = useState<number | null>(null);
  const [playerBalance, setPlayerBalance] = useState(1000);

  // Create session on mount
  React.useEffect(() => {
    createSession();
  }, []);

  const createSession = async () => {
    try {
      const response = await fetch('http://localhost:8000/api/sessions', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ type: 'sim', storage: 'memory' })
      });
      const data = await response.json();
      setSessionId(data.session_id);
    } catch (err) {
      setError('Failed to create session');
    }
  };

  const executeAction = useCallback(async (handId: number, action: string) => {
    if (!sessionId || phase !== 'action') return;

    setLoading(true);
    try {
      const actions = hands.map(h =>
        h.id === handId ? action : (h.action || 'stand')
      );

      const response = await fetch(
        `http://localhost:8000/api/phase2/sessions/${sessionId}/multi-hand`,
        {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            hands: hands.map(h => ({ cards: h.cards, bet: h.bet })),
            dealer: dealerCard,
            actions
          })
        }
      );

      if (!response.ok) throw new Error('API error');
      const data = await response.json();

      // Update hands with results
      setHands(data.hands.map((h: any) => ({
        ...h,
        splitAnalysis: h.split_analysis
      })));
      setDealerResult(data.dealer);
      setKpis(data.session_kpis);

      // Check if all hands have actions
      const allActed = data.hands.every((h: any) => h.action);
      if (allActed) setPhase('resolve');

    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unknown error');
    } finally {
      setLoading(false);
    }
  }, [sessionId, hands, dealerCard, phase]);

  const startRound = () => {
    setPhase('action');
    setDealerResult(null);
    setKpis(null);
    setHands([
      { id: 1, cards: ['A', '7'], bet: 10, splitDepth: 0, actionHistory: [] },
      { id: 2, cards: ['9', '9'], bet: 10, splitDepth: 0, actionHistory: [] },
      { id: 3, cards: ['10', '6'], bet: 10, splitDepth: 0, actionHistory: [] }
    ]);
    setSplitHands([]);
    setCurrentHandIndex(0);
    
    // Check if insurance should be offered
    if (dealerCard === 'A') {
      setShowInsurance(true);
      setInsuranceHandId(1); // Offer insurance on first hand
    }
  };

  const handleSplit = useCallback(async (handId: number) => {
    if (!sessionId || loading) return;

    setLoading(true);
    try {
      const hand = hands.find(h => h.id === handId);
      if (!hand) throw new Error('Hand not found');

      // Call split API
      const response = await fetch(
        `http://localhost:8000/api/phase3/sessions/${sessionId}/split`,
        {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            hand_id: handId,
            player_balance: 1000 // TODO: Get from game state
          })
        }
      );

      if (!response.ok) throw new Error('Split failed');
      const data = await response.json();

      if (data.success) {
        // Create split hands from response
        const newSplitHands = data.split_hands.map((h: any, idx: number) => ({
          id: handId * 100 + idx,
          cards: h.cards.map((c: any) => c.rank),
          bet: h.bet,
          splitDepth: h.split_depth,
          isSplit: true,
          action: undefined,
          result: undefined
        }));

        // Replace original hand with split hands
        const updatedHands = hands.map(h => 
          h.id === handId ? { ...h, isSplit: true } : h
        );
        setHands(updatedHands);
        setSplitHands(newSplitHands);
        setCurrentHandIndex(0);
      } else {
        setError(data.error_message || 'Split operation failed');
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unknown error');
    } finally {
      setLoading(false);
    }
  }, [sessionId, hands, loading]);

  const handleHandAction = useCallback(async (handId: number, action: string) => {
    if (action === 'stand') {
      // Advance to next hand if in split mode
      if (splitHands.length > 0) {
        if (currentHandIndex < splitHands.length - 1) {
          setCurrentHandIndex(currentHandIndex + 1);
        } else {
          // All split hands complete, proceed to dealer
          setSplitHands([]);
          setPhase('resolve');
        }
      } else {
        // Normal multi-hand flow
        await executeAction(handId, action);
      }
    } else {
      // Hit or Double - apply to current hand
      await executeAction(handId, action);
    }
  }, [splitHands, currentHandIndex, executeAction]);

  const canSplit = (hand: Hand) =>
    hand.cards.length === 2 && hand.cards[0] === hand.cards[1];

  const canDouble = (hand: Hand) =>
    hand.cards.length === 2;

  const canSurrender = (hand: Hand) =>
    hand.cards.length === 2 && !hand.action && !hand.surrendered;

  const getHandTotal = (hand: Hand): string => {
    if (Array.isArray(hand.total)) {
      return hand.total.join(' / ');
    }
    return hand.total?.toString() || '?';
  };

  const handleInsuranceAccept = useCallback(async (insuranceAmount: number) => {
    if (!sessionId || !insuranceHandId) return;

    setLoading(true);
    try {
      const response = await fetch(
        `http://localhost:8000/api/phase3/sessions/${sessionId}/insurance`,
        {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            hand_id: insuranceHandId,
            insurance_amount: insuranceAmount,
            original_bet: hands.find(h => h.id === insuranceHandId)?.bet || 0,
            player_balance: playerBalance,
            dealer_has_blackjack: false
          })
        }
      );

      if (!response.ok) throw new Error('Insurance failed');
      const data = await response.json();

      if (data.success) {
        setHands(hands.map(h =>
          h.id === insuranceHandId
            ? { ...h, insuranceTaken: true, insuranceAmount: insuranceAmount }
            : h
        ));
        setPlayerBalance(data.new_balance);
        setShowInsurance(false);
        setInsuranceHandId(null);
      } else {
        throw new Error(data.error_message || 'Insurance failed');
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unknown error');
    } finally {
      setLoading(false);
    }
  }, [sessionId, insuranceHandId, hands, playerBalance]);

  const handleInsuranceDecline = useCallback(async () => {
    setShowInsurance(false);
    setInsuranceHandId(null);
  }, []);

  const handleSurrender = useCallback(async (handId: number) => {
    if (!sessionId) return;

    setLoading(true);
    try {
      const hand = hands.find(h => h.id === handId);
      if (!hand) throw new Error('Hand not found');

      const response = await fetch(
        `http://localhost:8000/api/phase3/sessions/${sessionId}/surrender`,
        {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            hand_id: handId,
            player_balance: playerBalance
          })
        }
      );

      if (!response.ok) throw new Error('Surrender failed');
      const data = await response.json();

      if (data.success) {
        setHands(hands.map(h =>
          h.id === handId
            ? { ...h, surrendered: true, action: 'surrender', result: 'push', payout: data.refund_amount }
            : h
        ));
        setPlayerBalance(data.new_balance);
      } else {
        throw new Error(data.error_message || 'Surrender failed');
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unknown error');
    } finally {
      setLoading(false);
    }
  }, [sessionId, hands, playerBalance]);

  return (
    <div className="multi-hand-table">
      {/* Header */}
      <div className="table-header">
        <h2>Multi-Hand Blackjack</h2>
        <div className="phase-indicator">{phase.toUpperCase()}</div>
      </div>

      {/* Error Display */}
      {error && (
        <div className="error-banner" onClick={() => setError(null)}>
          ⚠️ {error}
        </div>
      )}

      {/* Dealer Section */}
      <div className="dealer-section">
        <h3>Dealer Shows</h3>
        <div className="dealer-cards">
          <Card value={dealerCard} />
          {dealerResult && (
            <>
              <Card value={dealerResult.holeCard || '?'} hidden={!dealerResult.holeCard} />
              {dealerResult.finalHand?.slice(2).map((card, i) => (
                <Card key={i} value={card} />
              ))}
            </>
          )}
        </div>
        {dealerResult && (
          <div className={`dealer-total ${dealerResult.busted ? 'busted' : ''}`}>
            Total: {dealerResult.total} {dealerResult.busted && '💥 BUSTED'}
          </div>
        )}
      </div>

      {/* Hands Grid */}
      <div className="hands-grid">
        {splitHands.length > 0 ? (
          <SplitHandsUI
            hands={splitHands}
            activeHandIndex={currentHandIndex}
            onSplit={handleSplit}
            onHandAction={handleHandAction}
            canSplit={(hand) => hand.cards.length === 2 && hand.cards[0] === hand.cards[1]}
            loading={loading}
            phase={phase}
          />
        ) : (
          hands.map(hand => (
            <div
              key={hand.id}
              className={`hand-card ${hand.result || ''} ${hand.action ? 'acted' : ''}`}
            >
              <div className="hand-header">
                <h4>Hand {hand.id}</h4>
                <div className="bet-amount">${hand.bet}</div>
              </div>

              {/* Cards */}
              <div className="hand-cards">
                {hand.cards.map((card, i) => (
                  <Card key={i} value={card} />
                ))}
              </div>

              {/* Total */}
              <div className="hand-total">
                Total: {getHandTotal(hand)}
              </div>

              {/* Advice */}
              {hand.advice && (
                <div className="advice-bubble">
                  💡 {hand.advice}
                </div>
              )}

              {/* Split Analysis */}
              {hand.splitAnalysis && (
                <div className={`split-badge ${hand.splitAnalysis.correct ? 'good' : 'bad'}`}>
                  Split EV: {hand.splitAnalysis.ev.toFixed(2)}
                  {hand.splitAnalysis.correct ? ' ✅' : ' ❌'}
                </div>
              )}

              {/* Action Buttons */}
              {phase === 'action' && !hand.action && !hand.surrendered && (
                <div className="action-buttons">
                  <ActionButton
                    action="hit"
                    onClick={() => executeAction(hand.id, 'hit')}
                    disabled={loading}
                    recommended={hand.advice?.includes('Hit')}
                  />
                  <ActionButton
                    action="stand"
                    onClick={() => executeAction(hand.id, 'stand')}
                    disabled={loading}
                    recommended={hand.advice?.includes('Stand')}
                  />
                  {canSplit(hand) && (
                    <ActionButton
                      action="split"
                      onClick={() => handleSplit(hand.id)}
                      disabled={loading}
                      recommended={hand.advice?.includes('Split')}
                    />
                  )}
                  {canDouble(hand) && (
                    <ActionButton
                      action="double"
                      onClick={() => executeAction(hand.id, 'double')}
                      disabled={loading}
                      recommended={hand.advice?.includes('Double')}
                    />
                  )}
                  <SurrenderButton
                    handId={hand.id.toString()}
                    originalBet={hand.bet}
                    isVisible={canSurrender(hand)}
                    isDisabled={loading || hand.action !== undefined}
                    onSurrender={() => handleSurrender(hand.id)}
                    isLoading={loading}
                  />
                </div>
              )}

              {/* Result */}
              {hand.result && (
                <div className={`result-overlay ${hand.result}`}>
                  <div className="result-text">{hand.result.toUpperCase()}</div>
                  <div className="payout">
                    {hand.payout && hand.payout > hand.bet ? '+' : ''}
                    ${hand.payout || 0}
                  </div>
                </div>
              )}
            </div>
          ))
        )}
      </div>

      {/* Session Stats */}
      {kpis && (
        <div className="session-stats">
          <div className="stat">
            <label>Total Bet</label>
            <div>${kpis.totalBet}</div>
          </div>
          <div className="stat">
            <label>Total Payout</label>
            <div className={kpis.totalPayout > kpis.totalBet ? 'positive' : ''}>
              ${kpis.totalPayout}
            </div>
          </div>
          <div className="stat">
            <label>Net Profit</label>
            <div className={kpis.netProfit >= 0 ? 'positive' : 'negative'}>
              {kpis.netProfit >= 0 ? '+' : ''}${kpis.netProfit}
            </div>
          </div>
          <div className="stat">
            <label>Accuracy</label>
            <div>{kpis.accuracy}%</div>
          </div>
        </div>
      )}

      {/* Controls */}
      <div className="table-controls">
        {phase === 'deal' && (
          <button className="deal-btn" onClick={startRound}>
            Deal Hands
          </button>
        )}
        {phase === 'resolve' && (
          <button className="deal-btn" onClick={startRound}>
            New Round
          </button>
        )}
      </div>

      {loading && <div className="loading-overlay">Processing...</div>}

      {/* Insurance Panel */}
      {showInsurance && insuranceHandId !== null && (
        <InsurancePanel
          handId={insuranceHandId.toString()}
          dealerUpcard={dealerCard}
          originalBet={hands.find(h => h.id === insuranceHandId)?.bet || 0}
          playerBalance={playerBalance}
          onAccept={handleInsuranceAccept}
          onDecline={handleInsuranceDecline}
          isLoading={loading}
        />
      )}
    </div>
  );
};
