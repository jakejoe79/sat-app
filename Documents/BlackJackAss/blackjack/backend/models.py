"""Pydantic models for BlackJack API"""
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
from enum import Enum
from rules import ShoeModel, SurrenderType


class ActionEnum(str, Enum):
    HIT = "HIT"
    STAND = "STAND"
    DOUBLE = "DOUBLE"
    SPLIT = "SPLIT"
    SURRENDER = "SURRENDER"


class OutcomeEnum(str, Enum):
    WIN = "WIN"
    LOSS = "LOSS"
    PUSH = "PUSH"
    BJ = "BJ"


class SourceEnum(str, Enum):
    MANUAL = "manual"
    SIM = "sim"


class StorageTypeEnum(str, Enum):
    MEMORY = "memory"
    TEMPDB = "tempdb"


class SessionTypeEnum(str, Enum):
    MANUAL = "manual"
    SIM = "sim"


class RulesPresetOut(BaseModel):
    """Pydantic response model for RulesPreset (FastAPI serialization)"""
    rules_id: str
    num_decks: int
    dealer_hits_soft_17: bool
    double_after_split: bool
    blackjack_payout: float
    shoe_model: ShoeModel
    surrender_type: SurrenderType
    double_any_two: bool
    max_split_hands: int
    resplit_aces: bool
    hit_split_aces: bool
    dealer_peeks_for_blackjack: bool
    
    class Config:
        use_enum_values = False  # Keep enums as objects for JSON serialization


class AdviceRequest(BaseModel):
    """Request model for /advice endpoint"""
    rules_id: str
    player_cards: list[str] = Field(..., min_items=1, max_items=10)
    dealer_upcard: str
    compute_ev: bool = False
    num_trials: int = Field(default=10000, ge=100, le=200000)


class AdviceResponse(BaseModel):
    """Response model for /advice endpoint"""
    recommended_action: str
    explanation: str
    recommended_ev: Optional[float] = None
    evs_by_action: Optional[Dict[str, float]] = None


class SimulateRequest(BaseModel):
    """Request model for /simulate endpoint"""
    rules_id: str
    num_hands: int = Field(default=100, ge=1, le=100000)
    casino_label: Optional[str] = None


class SimulateResponse(BaseModel):
    """Response model for /simulate endpoint"""
    success: bool
    hands_simulated: int
    snapshot: Optional[Dict[str, Any]] = None


class HandResolvedEvent(BaseModel):
    """Canonical event schema for a resolved blackjack hand"""
    ts: int  # Unix timestamp
    rulesId: str  # e.g., "6D_H17_DAS_LS_3to2"
    playerKey: str  # e.g., "HARD_12", "SOFT_18", "PAIR_8"
    dealerUpcard: str  # "2"-"A"
    userAction: ActionEnum
    recommendedAction: Optional[ActionEnum] = None
    outcome: OutcomeEnum
    netUnits: float  # +1, -1, +1.5, 0
    betUnits: float
    casinoLabel: Optional[str] = None
    source: SourceEnum = SourceEnum.MANUAL
    playerTotal: Optional[int] = None
    dealerTotal: Optional[int] = None
    playerBusted: Optional[bool] = None
    dealerBusted: Optional[bool] = None
    
    # --- Phase 2 fields (optional, additive) ---
    roundId: Optional[str] = None  # UUID: groups all hands from same round
    handId: Optional[str] = None  # UUID: identifies this specific subhand
    splitIndex: int = 0  # 0..(totalSplitHands-1): stable ordering within round
    totalSplitHands: int = 1  # Number of final hands in the round
    originPlayerKey: Optional[str] = None  # e.g., "PAIR_8" if this round started as a split
    originDecision: Optional[ActionEnum] = None  # Set to SPLIT when split occurred in this round


class SessionCreate(BaseModel):
    """Request to create a new session"""
    type: SessionTypeEnum = SessionTypeEnum.MANUAL
    storage: StorageTypeEnum = StorageTypeEnum.MEMORY
    rolling_limit: int = 5000


class SessionInfo(BaseModel):
    """Session metadata"""
    session_id: str
    type: SessionTypeEnum
    storage: StorageTypeEnum
    created_at: float
    hands: int


class KPIs(BaseModel):
    """Key performance indicators"""
    hands: int
    rounds: int  # Phase 2: count of unique rounds (incremented when splitIndex==0)
    netUnitsTotal: float
    netUnitsPerHand: float
    stdDevPerHand: float
    avgBet: float


class FrequencyItem(BaseModel):
    """Frequency item for categorical data"""
    key: str
    count: int
    probability: float


class SnapshotResponse(BaseModel):
    """Complete stats snapshot for dashboard"""
    kpis: KPIs
    distributions: dict
    tables: dict
    series: dict


class IngestResponse(BaseModel):
    """Response after ingesting a hand"""
    success: bool
    hand_id: Optional[str] = None
    snapshot: Optional[SnapshotResponse] = None
    error: Optional[str] = None


# --- Phase 2: Split Round Models ---

class SplitRoundHandIn(BaseModel):
    """Single hand in a split round"""
    playerKey: str
    userAction: ActionEnum
    outcome: OutcomeEnum
    netUnits: float
    betUnits: float = 1.0


class SplitRoundRequest(BaseModel):
    """Request to ingest a split round"""
    ts: Optional[int] = None
    rulesId: str
    dealerUpcard: str
    originPlayerKey: str
    source: SourceEnum = SourceEnum.MANUAL
    casinoLabel: Optional[str] = None
    hands: list[SplitRoundHandIn] = Field(..., min_items=2, max_items=8)


class SplitRoundResponse(BaseModel):
    """Response after ingesting a split round"""
    success: bool
    roundId: str
    handsIngested: int
    ts: int


# --- Phase 2: Simulation Models ---

class SimulateRoundRequest(BaseModel):
    """Request to simulate a single round"""
    rulesId: str
    betUnits: float = Field(default=1.0, gt=0)
    seed: Optional[int] = None  # For deterministic testing
    casinoLabel: Optional[str] = None


class SimulateRoundResponse(BaseModel):
    """Response after simulating a single round"""
    success: bool
    roundId: str
    handsIngested: int  # 1 for non-split, N for split
    ts: int



