from enum import Enum
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


class StanceEnum(str, Enum):
    LONG = "LONG"
    SHORT = "SHORT"
    NEUTRAL = "NEUTRAL"
    ABSTAIN = "ABSTAIN"


class MacroRegimeEnum(str, Enum):
    RISK_ON = "RISK_ON"
    RISK_OFF = "RISK_OFF"
    EVENT_LOCKOUT = "EVENT_LOCKOUT"
    NEUTRAL = "NEUTRAL"


class OrderTypeEnum(str, Enum):
    LIMIT = "LIMIT"
    MARKET = "MARKET"


class ProposedLevels(BaseModel):
    entry_zone: List[float] = Field(default_factory=list, description="[min_entry, max_entry]")
    stop_loss: float = Field(..., description="Hard stop loss price level")
    take_profit_1: float = Field(..., description="First take profit target (50% partial)")
    take_profit_2: Optional[float] = Field(None, description="Runner target")


class AgentAdvisory(BaseModel):
    cycle_id: str
    agent_id: str
    symbol: str
    timeframe: str = "M15"
    stance: StanceEnum
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    setup_type: Optional[str] = None
    proposed_levels: Optional[ProposedLevels] = None
    invalidation_condition: Optional[str] = None
    reasoning_summary: str
    ttl_seconds: int = 900
    risk_penalty: float = Field(default=0.0, ge=0.0, le=0.5, description="Applied by Devil's Advocate")
    metadata: Dict[str, Any] = Field(default_factory=dict)


class MacroAdvisory(BaseModel):
    cycle_id: str
    agent_id: str = "agent_macro_v1"
    regime: MacroRegimeEnum
    catalyst_window_active: bool = False
    lockout_active: bool = False
    catalyst_description: Optional[str] = None
    directional_bias: StanceEnum
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    reasoning_summary: str
    ttl_seconds: int = 1800


class TechnicalAdvisory(BaseModel):
    cycle_id: str
    agent_id: str = "agent_technical_v1"
    symbol: str
    timeframe: str = "M15"
    stance: StanceEnum
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    setup_type: str = "TECHNICAL_STRUCTURE"
    proposed_levels: ProposedLevels
    invalidation_condition: str
    reasoning_summary: str
    ttl_seconds: int = 900


class MicrostructureAdvisory(BaseModel):
    cycle_id: str
    agent_id: str = "agent_microstructure_v1"
    symbol: str
    execution_quality_score: float = Field(default=1.0, ge=0.0, le=1.0)
    slippage_risk: str = "LOW" # LOW, MEDIUM, HIGH, EXTREME
    recommended_order_type: OrderTypeEnum = OrderTypeEnum.LIMIT
    spread_acceptable: bool = True
    session_liquidity_regime: str = "ACTIVE"
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    reasoning_summary: str
    ttl_seconds: int = 300


class AdversarialAdvisory(BaseModel):
    cycle_id: str
    agent_id: str = "agent_adversarial_v1"
    counter_thesis: str
    top_invalidation_risks: List[str] = Field(default_factory=list)
    correlation_warning: Optional[str] = None
    risk_penalty: float = Field(default=0.0, ge=0.0, le=0.5)
    should_veto: bool = False
    reasoning_summary: str
    ttl_seconds: int = 600
