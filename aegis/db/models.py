from datetime import datetime
from sqlalchemy import (
    Column,
    String,
    Float,
    Integer,
    Boolean,
    DateTime,
    Text,
    JSON,
    ForeignKey,
)
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()


class MarketSnapshotModel(Base):
    __tablename__ = "market_snapshots"

    snapshot_id = Column(String(128), primary_key=True)
    symbol = Column(String(32), nullable=False, index=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    current_bid = Column(Float, nullable=False)
    current_ask = Column(Float, nullable=False)
    spread = Column(Float, nullable=False)
    spread_ratio = Column(Float, nullable=False)
    equity = Column(Float, nullable=False)
    data_json = Column(JSON, nullable=False)


class CycleResultModel(Base):
    __tablename__ = "cycle_results"

    cycle_id = Column(String(128), primary_key=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    symbol = Column(String(32), nullable=False, index=True)
    snapshot_price = Column(Float, nullable=False)
    macro_regime = Column(String(64), nullable=False)
    consensus_net_score = Column(Float, nullable=False)
    consensus_threshold = Column(Float, nullable=False)
    trade_approved = Column(Boolean, nullable=False)
    rejection_reason = Column(String(256), nullable=True)
    ticket_id = Column(String(128), nullable=True)
    agent_advisories = Column(JSON, nullable=False)
    risk_governor_audit = Column(JSON, nullable=False)


class AgentAdvisoryModel(Base):
    __tablename__ = "agent_advisories"

    id = Column(Integer, primary_key=True, autoincrement=True)
    cycle_id = Column(String(128), index=True, nullable=False)
    agent_id = Column(String(64), index=True, nullable=False)
    symbol = Column(String(32), nullable=False)
    stance = Column(String(32), nullable=False)
    confidence = Column(Float, nullable=False)
    setup_type = Column(String(64), nullable=True)
    risk_penalty = Column(Float, default=0.0)
    reasoning_summary = Column(Text, nullable=False)
    data_json = Column(JSON, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)


class TradeTicketModel(Base):
    __tablename__ = "trade_tickets"

    ticket_id = Column(String(128), primary_key=True)
    cycle_id = Column(String(128), index=True, nullable=False)
    symbol = Column(String(32), nullable=False, index=True)
    side = Column(String(16), nullable=False)
    order_type = Column(String(16), nullable=False)
    entry_price = Column(Float, nullable=False)
    lot_size = Column(Float, nullable=False)
    stop_loss = Column(Float, nullable=False)
    take_profit_1 = Column(Float, nullable=False)
    take_profit_2 = Column(Float, nullable=True)
    risk_usd = Column(Float, nullable=False)
    risk_pct = Column(Float, nullable=False)
    net_score = Column(Float, nullable=False)
    status = Column(String(32), nullable=False, default="PENDING")
    execution_price = Column(Float, nullable=True)
    slippage = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)
    agent_votes = Column(JSON, nullable=False)
    notes = Column(Text, nullable=True)


class PositionModel(Base):
    __tablename__ = "positions"

    position_id = Column(String(128), primary_key=True)
    ticket_id = Column(String(128), nullable=False, index=True)
    symbol = Column(String(32), nullable=False, index=True)
    side = Column(String(16), nullable=False)
    initial_lot_size = Column(Float, nullable=False)
    current_lot_size = Column(Float, nullable=False)
    entry_price = Column(Float, nullable=False)
    stop_loss = Column(Float, nullable=False)
    take_profit_1 = Column(Float, nullable=False)
    take_profit_2 = Column(Float, nullable=True)
    status = Column(String(32), nullable=False, default="OPEN")
    realized_pnl = Column(Float, default=0.0)
    realized_r_multiple = Column(Float, default=0.0)
    opened_at = Column(DateTime, default=datetime.utcnow)
    closed_at = Column(DateTime, nullable=True)
    attributions = Column(JSON, nullable=True)


class AgentHealthRecordModel(Base):
    __tablename__ = "agent_health_records"

    agent_id = Column(String(64), primary_key=True)
    name = Column(String(128), nullable=False)
    version = Column(String(32), default="1.0.0")
    status = Column(String(32), nullable=False, default="ACTIVE")
    health = Column(Float, nullable=False, default=100.0)
    weight = Column(Float, nullable=False, default=1.0)
    total_trades_participated = Column(Integer, default=0)
    winning_trades = Column(Integer, default=0)
    losing_trades = Column(Integer, default=0)
    consecutive_losses = Column(Integer, default=0)
    realized_pnl_usd = Column(Float, default=0.0)
    cumulative_r_multiple = Column(Float, default=0.0)
    sortino_ratio = Column(Float, default=0.0)
    profit_factor = Column(Float, default=0.0)
    shadow_trades_count = Column(Integer, default=0)
    shadow_positive_expectancy_count = Column(Integer, default=0)
    last_updated = Column(DateTime, default=datetime.utcnow)
    history = Column(JSON, nullable=False, default=list)


class SystemStateModel(Base):
    __tablename__ = "system_state"

    key = Column(String(64), primary_key=True)
    value = Column(JSON, nullable=False)

