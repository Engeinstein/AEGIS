from abc import ABC, abstractmethod
from typing import List, Optional, Tuple, Dict, Any
from aegis.schemas.order import TradeTicket, Position


class BaseExecutionBridge(ABC):
    """
    Abstract interface for trade execution bridges (Paper, MT5, CCXT).
    """

    @abstractmethod
    async def place_order(self, ticket: TradeTicket) -> Tuple[bool, Optional[str], Optional[Position]]:
        """Submits an approved trade ticket to the broker/exchange."""
        pass

    @abstractmethod
    async def modify_position(
        self,
        position_id: str,
        new_stop_loss: Optional[float] = None,
        new_take_profit: Optional[float] = None,
    ) -> bool:
        """Updates server-side Stop Loss and Take Profit levels."""
        pass

    @abstractmethod
    async def close_position(
        self,
        position_id: str,
        lot_size: Optional[float] = None,
        reason: str = "MANUAL_CLOSE",
    ) -> Tuple[bool, float, float]:
        """Closes full or partial position. Returns (success, realized_pnl, closed_lot)."""
        pass

    @abstractmethod
    async def get_open_positions(self) -> List[Position]:
        """Returns all currently open positions."""
        pass

    @abstractmethod
    async def get_account_equity(self) -> float:
        """Returns current account equity."""
        pass
