import asyncio
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime
from sqlalchemy import select
from aegis.db.session import AsyncSessionLocal
from aegis.db.models import (
    AgentHealthRecordModel,
    PositionModel,
    TradeTicketModel,
    CycleResultModel,
    SystemStateModel,
)
from aegis.schemas.survival import AgentHealthRecord, AgentStatus, CycleResult
from aegis.schemas.order import Position, TradeTicket, OrderSide, PositionStatus, OrderStatus
from aegis.schemas.advisory import OrderTypeEnum, StanceEnum
from aegis.config import settings

async def safe_db_op(op_func):
    async with AsyncSessionLocal() as session:
        try:
            res = await op_func(session)
            await session.commit()
            return res
        except Exception as e:
            await session.rollback()
            print(f"[Persistence] DB error: {e}")
            return None

async def _save_ledger(session, records: Dict[str, AgentHealthRecord]):
    for agent_id, rec in records.items():
        q = select(AgentHealthRecordModel).where(AgentHealthRecordModel.agent_id == agent_id)
        res = await session.execute(q)
        model = res.scalar_one_or_none() or AgentHealthRecordModel(agent_id=agent_id)
        if not model.last_updated:
            session.add(model)
        model.name, model.version, model.health, model.weight = rec.name, rec.version, rec.health, rec.weight
        model.status = rec.status.value if hasattr(rec.status, "value") else str(rec.status)
        model.total_trades_participated = rec.total_trades_participated
        model.winning_trades, model.losing_trades, model.consecutive_losses = rec.winning_trades, rec.losing_trades, rec.consecutive_losses
        model.realized_pnl_usd, model.cumulative_r_multiple = rec.realized_pnl_usd, rec.cumulative_r_multiple
        model.sortino_ratio, model.profit_factor = rec.sortino_ratio, rec.profit_factor
        model.shadow_trades_count = rec.shadow_trades_count
        model.shadow_positive_expectancy_count = rec.shadow_positive_expectancy_count
        model.last_updated, model.history = rec.last_updated, rec.history

def save_ledger_state_async(records: Dict[str, AgentHealthRecord]):
    async def op(session): await _save_ledger(session, records)
    asyncio.create_task(safe_db_op(op))

async def _save_single_position(session, pos: Position):
    q = select(PositionModel).where(PositionModel.position_id == pos.position_id)
    res = await session.execute(q)
    model = res.scalar_one_or_none() or PositionModel(position_id=pos.position_id)
    if not model.opened_at:
        session.add(model)
    model.ticket_id, model.symbol = pos.ticket_id, pos.symbol
    model.side = pos.side.value if hasattr(pos.side, "value") else str(pos.side)
    model.initial_lot_size, model.current_lot_size = pos.initial_lot_size, pos.current_lot_size
    model.entry_price, model.stop_loss = pos.entry_price, pos.stop_loss
    model.take_profit_1, model.take_profit_2 = pos.take_profit_1, pos.take_profit_2
    model.status = pos.status.value if hasattr(pos.status, "value") else str(pos.status)
    model.realized_pnl, model.realized_r_multiple = pos.realized_pnl, pos.realized_r_multiple
    model.opened_at, model.closed_at, model.attributions = pos.opened_at, pos.closed_at, pos.agent_attributions

def save_position_async(pos: Position):
    async def op(session): await _save_single_position(session, pos)
    asyncio.create_task(safe_db_op(op))

async def _save_balance(session, balance: float):
    q_bal = select(SystemStateModel).where(SystemStateModel.key == "paper_balance")
    model = (await session.execute(q_bal)).scalar_one_or_none() or SystemStateModel(key="paper_balance", value={})
    if not model.value:
        session.add(model)
    model.value = {"balance": balance}

def save_balance_async(balance: float):
    async def op(session): await _save_balance(session, balance)
    asyncio.create_task(safe_db_op(op))

async def _save_cycle(session, cycle: CycleResult):
    model = CycleResultModel(
        cycle_id=cycle.cycle_id, timestamp=cycle.timestamp, symbol=cycle.symbol,
        snapshot_price=cycle.snapshot_price, macro_regime=cycle.macro_regime,
        consensus_net_score=cycle.consensus_net_score, consensus_threshold=cycle.consensus_threshold,
        trade_approved=cycle.trade_approved, rejection_reason=cycle.rejection_reason,
        ticket_id=cycle.ticket_id, agent_advisories=cycle.agent_advisories, risk_governor_audit=cycle.risk_governor_audit
    )
    session.add(model)

def save_cycle_async(cycle: CycleResult):
    async def op(session): await _save_cycle(session, cycle)
    asyncio.create_task(safe_db_op(op))

async def _save_ticket(session, ticket: TradeTicket):
    q = select(TradeTicketModel).where(TradeTicketModel.ticket_id == ticket.ticket_id)
    model = (await session.execute(q)).scalar_one_or_none() or TradeTicketModel(ticket_id=ticket.ticket_id)
    if not model.created_at:
        session.add(model)
    model.cycle_id, model.symbol = ticket.cycle_id, ticket.symbol
    model.side = ticket.side.value if hasattr(ticket.side, "value") else str(ticket.side)
    model.order_type = ticket.order_type.value if hasattr(ticket.order_type, "value") else str(ticket.order_type)
    model.entry_price, model.lot_size, model.stop_loss = ticket.entry_price, ticket.lot_size, ticket.stop_loss
    model.take_profit_1, model.take_profit_2 = ticket.take_profit_1, ticket.take_profit_2
    model.risk_usd, model.risk_pct, model.net_score = ticket.risk_usd, ticket.risk_pct, ticket.net_score
    model.status = ticket.status.value if hasattr(ticket.status, "value") else str(ticket.status)
    model.execution_price, model.slippage, model.created_at = ticket.execution_price, ticket.slippage, ticket.created_at
    model.agent_votes, model.notes = ticket.agent_votes, ticket.notes

def save_ticket_async(ticket: TradeTicket):
    async def op(session): await _save_ticket(session, ticket)
    asyncio.create_task(safe_db_op(op))

async def _save_system_state(session, key: str, value: Any):
    q = select(SystemStateModel).where(SystemStateModel.key == key)
    model = (await session.execute(q)).scalar_one_or_none() or SystemStateModel(key=key, value={})
    if not model.value:
        session.add(model)
    model.value = value

def save_system_state_async(key: str, value: Any):
    async def op(session): await _save_system_state(session, key, value)
    asyncio.create_task(safe_db_op(op))

async def load_orchestrator_state(orch) -> bool:
    from aegis.execution.paper import PaperBrokerBridge
    async with AsyncSessionLocal() as session:
        try:
            # 1. Survival Ledger
            ledger_models = (await session.execute(select(AgentHealthRecordModel))).scalars().all()
            if ledger_models:
                print(f"[Persistence] Loading {len(ledger_models)} agent records.")
                for m in ledger_models:
                    try: status_enum = AgentStatus(m.status)
                    except: status_enum = AgentStatus.ACTIVE
                    orch.ledger.records[m.agent_id] = AgentHealthRecord(
                        agent_id=m.agent_id, name=m.name, version=m.version, status=status_enum,
                        health=m.health, weight=m.weight, total_trades_participated=m.total_trades_participated,
                        winning_trades=m.winning_trades, losing_trades=m.losing_trades, consecutive_losses=m.consecutive_losses,
                        realized_pnl_usd=m.realized_pnl_usd, cumulative_r_multiple=m.cumulative_r_multiple,
                        sortino_ratio=m.sortino_ratio, profit_factor=m.profit_factor, shadow_trades_count=m.shadow_trades_count,
                        shadow_positive_expectancy_count=m.shadow_positive_expectancy_count, last_updated=m.last_updated or datetime.utcnow(),
                        history=m.history or []
                    )
            # 2. Paper Broker Balance
            model_bal = (await session.execute(select(SystemStateModel).where(SystemStateModel.key == "paper_balance"))).scalar_one_or_none()
            if model_bal and isinstance(orch.bridge, PaperBrokerBridge):
                bal = model_bal.value.get("balance", settings.initial_equity)
                orch.bridge.balance = bal
                orch.bridge.equity = bal
                orch.risk_governor.sync_equity(bal)
                print(f"[Persistence] Loaded Paper Broker Balance: ${bal:,.2f}")
            # 3. Open Positions
            pos_models = (await session.execute(select(PositionModel).where(PositionModel.status.in_(["OPEN", "BREAK_EVEN", "TP1_HIT"])))).scalars().all()
            if pos_models and isinstance(orch.bridge, PaperBrokerBridge):
                print(f"[Persistence] Loading {len(pos_models)} open positions.")
                for m in pos_models:
                    try: side_enum = OrderSide(m.side)
                    except: side_enum = OrderSide.BUY
                    try: status_enum = PositionStatus(m.status)
                    except: status_enum = PositionStatus.OPEN
                    orch.bridge.positions[m.position_id] = Position(
                        position_id=m.position_id, ticket_id=m.ticket_id, symbol=m.symbol, side=side_enum,
                        initial_lot_size=m.initial_lot_size, current_lot_size=m.current_lot_size,
                        entry_price=m.entry_price, current_price=m.entry_price, stop_loss=m.stop_loss,
                        initial_stop_loss=m.stop_loss, take_profit_1=m.take_profit_1, take_profit_2=m.take_profit_2,
                        status=status_enum, unrealized_pnl=0.0, realized_pnl=m.realized_pnl, realized_r_multiple=m.realized_r_multiple,
                        is_break_even_set=(m.status == "BREAK_EVEN"), is_tp1_reached=(m.status == "TP1_HIT"),
                        opened_at=m.opened_at or datetime.utcnow(), closed_at=m.closed_at, agent_attributions=m.attributions or {}
                    )
            # 4. Pending Tickets
            ticket_models = (await session.execute(select(TradeTicketModel).where(TradeTicketModel.status == "PENDING"))).scalars().all()
            if ticket_models:
                print(f"[Persistence] Loading {len(ticket_models)} pending tickets.")
                for m in ticket_models:
                    try: side_enum = OrderSide(m.side)
                    except: side_enum = OrderSide.BUY
                    try: ot_enum = OrderTypeEnum(m.order_type)
                    except: ot_enum = OrderTypeEnum.MARKET
                    try: t_status_enum = OrderStatus(m.status)
                    except: t_status_enum = OrderStatus.PENDING
                    orch.pending_tickets[m.ticket_id] = TradeTicket(
                        ticket_id=m.ticket_id, cycle_id=m.cycle_id, symbol=m.symbol, side=side_enum, order_type=ot_enum,
                        entry_price=m.entry_price, lot_size=m.lot_size, stop_loss=m.stop_loss, take_profit_1=m.take_profit_1,
                        take_profit_2=m.take_profit_2, risk_usd=m.risk_usd, risk_pct=m.risk_pct, net_score=m.net_score,
                        created_at=m.created_at or datetime.utcnow(), status=t_status_enum, execution_price=m.execution_price,
                        slippage=m.slippage or 0.0, agent_votes=m.agent_votes or {}, notes=m.notes
                    )
            # 5. History Cache
            cycle_models = (await session.execute(select(CycleResultModel).order_by(CycleResultModel.timestamp.desc()).limit(10))).scalars().all()
            if cycle_models:
                orch.cycle_history = []
                for m in reversed(cycle_models):
                    orch.cycle_history.append(CycleResult(
                        cycle_id=m.cycle_id, timestamp=m.timestamp or datetime.utcnow(), symbol=m.symbol,
                        snapshot_price=m.snapshot_price, macro_regime=m.macro_regime, consensus_net_score=m.consensus_net_score,
                        consensus_threshold=m.consensus_threshold, trade_approved=m.trade_approved, rejection_reason=m.rejection_reason,
                        ticket_id=m.ticket_id, agent_advisories=m.agent_advisories or {}, risk_governor_audit=m.risk_governor_audit or {}
                    ))
            # 6. Risk State
            m_peak = (await session.execute(select(SystemStateModel).where(SystemStateModel.key == "risk_peak_equity"))).scalar_one_or_none()
            if m_peak: orch.risk_governor.peak_equity = float(m_peak.value.get("value", settings.initial_equity))
            m_start = (await session.execute(select(SystemStateModel).where(SystemStateModel.key == "risk_day_start_equity"))).scalar_one_or_none()
            if m_start:
                orch.risk_governor.day_start_equity = float(m_start.value.get("value", settings.initial_equity))
                orch.risk_governor.last_equity_update_date = datetime.strptime(m_start.value.get("date", datetime.utcnow().strftime("%Y-%m-%d")), "%Y-%m-%d").date()
            print("[Persistence] State loading complete.")
            return True
        except Exception as e:
            print(f"[Persistence] Error loading state: {e}")
            return False
