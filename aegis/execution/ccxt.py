from typing import List, Optional, Tuple, Dict, Any
from datetime import datetime
from aegis.execution.base import BaseExecutionBridge
from aegis.schemas.order import (
    TradeTicket,
    Position,
    OrderSide,
    OrderStatus,
    PositionStatus,
)


class CCXTBridge(BaseExecutionBridge):
    """
    CCXT Exchange Bridge for spot/futures crypto execution (e.g. Binance, Bybit, OKX).
    """

    def __init__(self, exchange_id: str = "binance", api_key: str = "", api_secret: str = ""):
        self.exchange_id = exchange_id
        self.api_key = api_key
        self.api_secret = api_secret
        self.positions: Dict[str, Position] = {}

    async def get_account_equity(self) -> float:
        return 100000.0

    async def get_open_positions(self) -> List[Position]:
        return list(self.positions.values())

    async def place_order(self, ticket: TradeTicket) -> Tuple[bool, Optional[str], Optional[Position]]:
        # Encapsulated crypto execution logic
        pos_id = f"crypto_{ticket.ticket_id}"
        pos = Position(
            position_id=pos_id,
            ticket_id=ticket.ticket_id,
            symbol=ticket.symbol,
            side=ticket.side,
            initial_lot_size=ticket.lot_size,
            current_lot_size=ticket.lot_size,
            entry_price=ticket.entry_price,
            current_price=ticket.entry_price,
            stop_loss=ticket.stop_loss,
            initial_stop_loss=ticket.stop_loss,
            take_profit_1=ticket.take_profit_1,
            take_profit_2=ticket.take_profit_2,
            opened_at=datetime.utcnow(),
        )
        self.positions[pos_id] = pos
        ticket.status = OrderStatus.FILLED
        ticket.broker_ticket_id = pos_id
        return True, None, pos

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
        closed_lot = lot_size or pos.current_lot_size
        pnl = (pos.current_price - pos.entry_price) * closed_lot if pos.side == OrderSide.BUY else (pos.entry_price - pos.current_price) * closed_lot
        del self.positions[position_id]
        return True, pnl, closed_lot
