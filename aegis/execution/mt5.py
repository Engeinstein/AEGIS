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

try:
    import MetaTrader5 as mt5
    MT5_AVAILABLE = True
except ImportError:
    MT5_AVAILABLE = False


class MetaTrader5Bridge(BaseExecutionBridge):
    def __init__(self):
        self.connected = False
        if MT5_AVAILABLE:
            self._connect()

    def _connect(self) -> bool:
        if not MT5_AVAILABLE:
            return False
        if settings.mt5_path:
            init_ok = mt5.initialize(path=settings.mt5_path)
        else:
            init_ok = mt5.initialize()

        if init_ok and settings.mt5_account and settings.mt5_password and settings.mt5_server:
            login_ok = mt5.login(
                login=settings.mt5_account,
                password=settings.mt5_password,
                server=settings.mt5_server,
            )
            self.connected = login_ok
            return login_ok
        self.connected = init_ok
        return init_ok

    def get_broker_display_name(self) -> str:
        if not self.connected or not MT5_AVAILABLE:
            return "METATRADER 5 (DISCONNECTED)"
        acc = mt5.account_info()
        if acc:
            return f"MT5 LIVE ({acc.server} #{acc.login})"
        return "METATRADER 5"

    async def get_account_equity(self) -> float:
        if not self.connected or not MT5_AVAILABLE:
            return settings.initial_equity
        account_info = mt5.account_info()
        return account_info.equity if account_info else settings.initial_equity

    async def get_open_positions(self) -> List[Position]:
        if not self.connected or not MT5_AVAILABLE:
            return []
        mt5_positions = mt5.positions_get()
        if mt5_positions is None:
            return []

        positions: List[Position] = []
        for p in mt5_positions:
            side = OrderSide.BUY if p.type == mt5.ORDER_TYPE_BUY else OrderSide.SELL
            positions.append(
                Position(
                    position_id=str(p.ticket),
                    ticket_id=str(p.identifier or p.ticket),
                    symbol=p.symbol,
                    side=side,
                    initial_lot_size=p.volume,
                    current_lot_size=p.volume,
                    entry_price=p.price_open,
                    current_price=p.price_current,
                    stop_loss=p.sl,
                    initial_stop_loss=p.sl,
                    take_profit_1=p.tp,
                    unrealized_pnl=p.profit,
                    opened_at=datetime.fromtimestamp(p.time),
                )
            )
        return positions

    def _get_supported_filling_modes(self, symbol: str) -> List[int]:
        """
        Determines supported MT5 filling modes in order of preference.
        MT5 filling mode bitmask (symbol_info.filling_mode):
        SYMBOL_FILLING_FOK = 1
        SYMBOL_FILLING_IOC = 2
        """
        if not MT5_AVAILABLE:
            return [0]
        info = mt5.symbol_info(symbol)
        if info is None:
            return [
                getattr(mt5, "ORDER_FILLING_IOC", 1),
                getattr(mt5, "ORDER_FILLING_FOK", 0),
                getattr(mt5, "ORDER_FILLING_RETURN", 2),
            ]

        filling_mode = getattr(info, "filling_mode", 0)
        modes: List[int] = []

        # If IOC supported (bit 1)
        if filling_mode & 2:
            modes.append(getattr(mt5, "ORDER_FILLING_IOC", 1))
        # If FOK supported (bit 0)
        if filling_mode & 1:
            modes.append(getattr(mt5, "ORDER_FILLING_FOK", 0))

        # Always append RETURN (mode 2) as fallback or for market execution
        return_mode = getattr(mt5, "ORDER_FILLING_RETURN", 2)
        if return_mode not in modes:
            modes.append(return_mode)

        # Fallback to include any missing modes just in case broker reports filling_mode=0
        for m in [getattr(mt5, "ORDER_FILLING_FOK", 0), getattr(mt5, "ORDER_FILLING_IOC", 1)]:
            if m not in modes:
                modes.append(m)

        return modes

    async def place_order(self, ticket: TradeTicket) -> Tuple[bool, Optional[str], Optional[Position]]:
        if not self.connected or not MT5_AVAILABLE:
            return False, "MT5 terminal not connected", None

        order_type = mt5.ORDER_TYPE_BUY if ticket.side == OrderSide.BUY else mt5.ORDER_TYPE_SELL
        tick_info = mt5.symbol_info_tick(ticket.symbol)
        if tick_info is None:
            return False, f"Cannot get tick quote for symbol {ticket.symbol}", None

        price = tick_info.ask if ticket.side == OrderSide.BUY else tick_info.bid

        request = {
            "action": mt5.TRADE_ACTION_DEAL,
            "symbol": ticket.symbol,
            "volume": ticket.lot_size,
            "type": order_type,
            "price": price,
            "sl": ticket.stop_loss,
            "tp": ticket.take_profit_1,
            "deviation": 20,
            "magic": 100888,
            "comment": f"AEGIS_{ticket.cycle_id[:8]}",
            "type_time": mt5.ORDER_TIME_GTC,
            "type_filling": mt5.ORDER_FILLING_IOC,
        }

        filling_modes = self._get_supported_filling_modes(ticket.symbol)
        result = None
        last_comment = None
        last_retcode = None

        for fill_mode in filling_modes:
            request["type_filling"] = fill_mode
            result = mt5.order_send(request)
            if result is None:
                continue
            if result.retcode == mt5.TRADE_RETCODE_DONE:
                break
            last_comment = result.comment
            last_retcode = result.retcode
            # Error 10030 is TRADE_RETCODE_INVALID_FILL ("Unsupported filling mode")
            if result.retcode == 10030 or result.retcode == getattr(mt5, "TRADE_RETCODE_INVALID_FILL", 10030):
                continue
            else:
                break

        if result is None or result.retcode != mt5.TRADE_RETCODE_DONE:
            comment = result.comment if result else (last_comment or "Unknown error")
            retcode = result.retcode if result else (last_retcode or -1)
            return False, f"MT5 order error: {comment} (code: {retcode})", None

        position = Position(
            position_id=str(result.order),
            ticket_id=ticket.ticket_id,
            symbol=ticket.symbol,
            side=ticket.side,
            initial_lot_size=ticket.lot_size,
            current_lot_size=ticket.lot_size,
            entry_price=result.price,
            current_price=result.price,
            stop_loss=ticket.stop_loss,
            initial_stop_loss=ticket.stop_loss,
            take_profit_1=ticket.take_profit_1,
            take_profit_2=ticket.take_profit_2,
            opened_at=datetime.utcnow(),
        )

        ticket.status = OrderStatus.FILLED
        ticket.broker_ticket_id = str(result.order)
        ticket.execution_price = result.price
        return True, None, position

    async def modify_position(
        self,
        position_id: str,
        new_stop_loss: Optional[float] = None,
        new_take_profit: Optional[float] = None,
    ) -> bool:
        if not self.connected or not MT5_AVAILABLE:
            return False
        ticket_int = int(position_id)
        request = {
            "action": mt5.TRADE_ACTION_SLTP,
            "position": ticket_int,
            "sl": new_stop_loss or 0.0,
            "tp": new_take_profit or 0.0,
        }
        res = mt5.order_send(request)
        return res.retcode == mt5.TRADE_RETCODE_DONE

    async def close_position(
        self,
        position_id: str,
        lot_size: Optional[float] = None,
        reason: str = "MANUAL_CLOSE",
    ) -> Tuple[bool, float, float]:
        if not self.connected or not MT5_AVAILABLE:
            return False, 0.0, 0.0
        ticket_int = int(position_id)
        positions = mt5.positions_get(ticket=ticket_int)
        if not positions:
            return False, 0.0, 0.0

        pos = positions[0]
        close_type = mt5.ORDER_TYPE_SELL if pos.type == mt5.ORDER_TYPE_BUY else mt5.ORDER_TYPE_BUY
        tick_info = mt5.symbol_info_tick(pos.symbol)
        if tick_info is None:
            return False, 0.0, 0.0
        price = tick_info.bid if pos.type == mt5.ORDER_TYPE_BUY else tick_info.ask
        volume = lot_size or pos.volume

        request = {
            "action": mt5.TRADE_ACTION_DEAL,
            "symbol": pos.symbol,
            "volume": volume,
            "type": close_type,
            "position": ticket_int,
            "price": price,
            "deviation": 20,
            "magic": 100888,
            "comment": f"AEGIS_CLOSE_{reason}",
            "type_time": mt5.ORDER_TIME_GTC,
            "type_filling": mt5.ORDER_FILLING_IOC,
        }

        filling_modes = self._get_supported_filling_modes(pos.symbol)
        res = None
        for fill_mode in filling_modes:
            request["type_filling"] = fill_mode
            res = mt5.order_send(request)
            if res is None:
                continue
            if res.retcode == mt5.TRADE_RETCODE_DONE:
                return True, pos.profit, volume
            if res.retcode == 10030 or res.retcode == getattr(mt5, "TRADE_RETCODE_INVALID_FILL", 10030):
                continue
            else:
                break

        return False, 0.0, 0.0
