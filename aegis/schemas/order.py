from enum import Enum
from typing import Optional, List, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field
from aegis.schemas.advisory import StanceEnum, OrderTypeEnum


class OrderSide(str, Enum):
    BUY = "BUY"
    SELL = "SELL"


class OrderStatus(str, Enum):
    PENDING = "PENDING"
    FILLED = "FILLED"
    PARTIALLY_FILLED = "PARTIALLY_FILLED"
    CANCELLED = "CANCELLED"
    REJECTED = "REJECTED"


class PositionStatus(str, Enum):
    OPEN = "OPEN"
    BREAK_EVEN = "BREAK_EVEN"
    TP1_HIT = "TP1_HIT"
    CLOSED_TP = "CLOSED_TP"
    CLOSED_SL = "CLOSED_SL"
    CLOSED_MANUAL = "CLOSED_MANUAL"
    CLOSED_EMERGENCY = "CLOSED_EMERGENCY"


class TradeTicket(BaseModel):
    ticket_id: str
    cycle_id: str
    symbol: str
    side: OrderSide
    order_type: OrderTypeEnum
    entry_price: float
    lot_size: float
    stop_loss: float
    take_profit_1: float
    take_profit_2: Optional[float] = None
    risk_usd: float
    risk_pct: float
    net_score: float
    created_at: datetime = Field(default_factory=datetime.utcnow)
    status: OrderStatus = OrderStatus.PENDING
    broker_ticket_id: Optional[str] = None
    execution_price: Optional[float] = None
    slippage: float = 0.0
    agent_votes: Dict[str, Dict[str, Any]] = Field(default_factory=dict)
    risk_penalty: float = 0.0
    notes: Optional[str] = None


class Position(BaseModel):
    position_id: str
    ticket_id: str
    symbol: str
    side: OrderSide
    initial_lot_size: float
    current_lot_size: float
    entry_price: float
    current_price: float
    stop_loss: float
    initial_stop_loss: float
    take_profit_1: float
    take_profit_2: Optional[float] = None
    status: PositionStatus = PositionStatus.OPEN
    unrealized_pnl: float = 0.0
    realized_pnl: float = 0.0
    realized_r_multiple: float = 0.0
    is_break_even_set: bool = False
    is_tp1_reached: bool = False
    opened_at: datetime = Field(default_factory=datetime.utcnow)
    closed_at: Optional[datetime] = None
    agent_attributions: Dict[str, float] = Field(default_factory=dict)
