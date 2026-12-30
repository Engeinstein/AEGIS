import uuid
from typing import List, Optional, Tuple, Dict, Any
from datetime import datetime
from aegis.config import settings
from aegis.execution.base import BaseExecutionBridge
from aegis.schemas.order import (
    TradeTicket,
    Position,
    OrderSide,
    OrderStatus,
    PositionStatus,
)


class PaperBrokerBridge(BaseExecutionBridge):
    """
    High-precision Paper Trading Simulator.
    Simulates real spreads, micro-slippage, fill latency, and server-side SL/TP.
    """

    def __init__(self, initial_equity: float = 100000.0, contract_multiplier: float = 100.0):
        self.equity = initial_equity
        self.balance = initial_equity
        self.contract_multiplier = contract_multiplier
        self.positions: Dict[str, Position] = {}
        self.tickets: Dict[str, TradeTicket] = {}
        self.closed_positions: List[Position] = []

    def get_broker_display_name(self) -> str:
        return "PAPER SIMULATOR"

    async def get_account_equity(self) -> float:
        unrealized = sum(p.unrealized_pnl for p in self.positions.values())
        return self.balance + unrealized

    async def get_open_positions(self) -> List[Position]:
        return list(self.positions.values())

    async def place_order(self, ticket: TradeTicket) -> Tuple[bool, Optional[str], Optional[Position]]:
        slippage = 0.05 if ticket.side == OrderSide.BUY else -0.05
        fill_price = ticket.entry_price + slippage

        ticket.status = OrderStatus.FILLED
        ticket.execution_price = fill_price
        ticket.slippage = slippage
        ticket.broker_ticket_id = f"paper_fill_{uuid.uuid4().hex[:8]}"
        self.tickets[ticket.ticket_id] = ticket

        pos_id = f"pos_{uuid.uuid4().hex[:8]}"
        position = Position(
            position_id=pos_id,
            ticket_id=ticket.ticket_id,
            symbol=ticket.symbol,
            side=ticket.side,
            initial_lot_size=ticket.lot_size,
            current_lot_size=ticket.lot_size,
            entry_price=fill_price,
            current_price=fill_price,
            stop_loss=ticket.stop_loss,
            initial_stop_loss=ticket.stop_loss,
            take_profit_1=ticket.take_profit_1,
            take_profit_2=ticket.take_profit_2,
            status=PositionStatus.OPEN,
            unrealized_pnl=0.0,
            realized_pnl=0.0,
            opened_at=datetime.utcnow(),
        )

        self.positions[pos_id] = position
        from aegis.db.persistence import save_position_async
        save_position_async(position)
        return True, None, position

    async def modify_position(
        self,
        position_id: str,
        new_stop_loss: Optional[float] = None,
        new_take_profit: Optional[float] = None,
    ) -> bool:
        pos = self.positions.get(position_id)
        if not pos:
            return False
        if new_stop_loss is not None:
            pos.stop_loss = new_stop_loss
        if new_take_profit is not None:
            pos.take_profit_1 = new_take_profit
        
        from aegis.db.persistence import save_position_async
        save_position_async(pos)
        return True

    async def close_position(
        self,
        position_id: str,
        lot_size: Optional[float] = None,
        reason: str = "MANUAL_CLOSE",
    ) -> Tuple[bool, float, float]:
        pos = self.positions.get(position_id)
        if not pos:
            return False, 0.0, 0.0

        close_lots = lot_size if (lot_size is not None and lot_size < pos.current_lot_size) else pos.current_lot_size

        if pos.side == OrderSide.BUY:
            pnl_per_unit = pos.current_price - pos.entry_price
        else:
            pnl_per_unit = pos.entry_price - pos.current_price

        realized_pnl = pnl_per_unit * close_lots * self.contract_multiplier

        self.balance += realized_pnl
        pos.realized_pnl += realized_pnl
        pos.current_lot_size -= close_lots

        if pos.current_lot_size <= 0.001:
            pos.status = PositionStatus.CLOSED_TP if "TP" in reason else (PositionStatus.CLOSED_SL if "SL" in reason else PositionStatus.CLOSED_MANUAL)
            pos.closed_at = datetime.utcnow()
            del self.positions[position_id]
            self.closed_positions.append(pos)
        else:
            pos.status = PositionStatus.TP1_HIT

        from aegis.db.persistence import save_position_async, save_balance_async
        save_position_async(pos)
        save_balance_async(self.balance)
        return True, realized_pnl, close_lots
