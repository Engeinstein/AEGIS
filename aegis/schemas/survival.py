from enum import Enum
from typing import Optional, List, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field


class AgentStatus(str, Enum):
    ACTIVE = "ACTIVE"
    PROBATION = "PROBATION"
    ARCHIVED = "ARCHIVED"
    MUTATED_SHADOW = "MUTATED_SHADOW"


class AgentHealthRecord(BaseModel):
    agent_id: str
    name: str
    version: str = "1.0.0"
    status: AgentStatus = AgentStatus.ACTIVE
    health: float = 100.0
    weight: float = 1.0
    total_trades_participated: int = 0
    winning_trades: int = 0
    losing_trades: int = 0
    consecutive_losses: int = 0
    realized_pnl_usd: float = 0.0
    cumulative_r_multiple: float = 0.0
    sortino_ratio: float = 0.0
    profit_factor: float = 0.0
    shadow_trades_count: int = 0
    shadow_positive_expectancy_count: int = 0
    last_updated: datetime = Field(default_factory=datetime.utcnow)
    history: List[Dict[str, Any]] = Field(default_factory=list)


class CycleResult(BaseModel):
    cycle_id: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    symbol: str
    snapshot_price: float
    macro_regime: str
    consensus_net_score: float
    consensus_threshold: float
    trade_approved: bool
    rejection_reason: Optional[str] = None
    ticket_id: Optional[str] = None
    agent_advisories: Dict[str, Any] = Field(default_factory=dict)
    risk_governor_audit: Dict[str, Any] = Field(default_factory=dict)
