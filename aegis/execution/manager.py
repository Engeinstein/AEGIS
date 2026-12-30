from typing import List, Dict, Any, Optional
from datetime import datetime
from aegis.execution.base import BaseExecutionBridge
from aegis.schemas.order import Position, OrderSide, PositionStatus
from aegis.survival.ledger import SurvivalLedger


class TradeLifecycleManager:
    def __init__(self, bridge: BaseExecutionBridge, ledger: SurvivalLedger):
        self.bridge = bridge
        self.ledger = ledger
        self.closed_events: List[Dict[str, Any]] = []

    async def update_tick(
        self,
        symbol: str,
        current_bid: float,
        current_ask: float,
        atr_14: float = 1.5,
        macro_lockout: bool = False,
        agent_advisories_cache: Optional[Dict[str, Dict[str, Any]]] = None,
    ) -> List[Dict[str, Any]]:
        events = []
        positions = await self.bridge.get_open_positions()

        for pos in positions:
            if pos.symbol != symbol:
                continue

            current_price = current_bid if pos.side == OrderSide.BUY else current_ask
            pos.current_price = current_price

            initial_r_distance = abs(pos.entry_price - pos.initial_stop_loss)
            if initial_r_distance <= 0:
                initial_r_distance = 1.0

            if pos.side == OrderSide.BUY:
                current_r = (current_price - pos.entry_price) / initial_r_distance
                is_sl_hit = current_price <= pos.stop_loss
                is_tp1_hit = current_price >= pos.take_profit_1
                is_tp2_hit = pos.take_profit_2 is not None and current_price >= pos.take_profit_2
            else:
                current_r = (pos.entry_price - current_price) / initial_r_distance
                is_sl_hit = current_price >= pos.stop_loss
                is_tp1_hit = current_price <= pos.take_profit_1
                is_tp2_hit = pos.take_profit_2 is not None and current_price <= pos.take_profit_2

            if is_sl_hit:
                success, pnl, closed_lots = await self.bridge.close_position(
                    pos.position_id,
                    lot_size=pos.current_lot_size,
                    reason="SL_HIT",
                )
                if success:
                    final_r = -1.0 if not pos.is_break_even_set else 0.0
                    pos.realized_r_multiple = final_r
                    event = {
                        "event": "STOP_LOSS_HIT",
                        "position_id": pos.position_id,
                        "realized_pnl": pnl,
                        "realized_r": final_r,
                    }
                    events.append(event)
                    self._attribute_outcome(pos, final_r, pnl, False, agent_advisories_cache)
                    continue

            if is_tp2_hit:
                success, pnl, closed_lots = await self.bridge.close_position(
                    pos.position_id,
                    lot_size=pos.current_lot_size,
                    reason="TP2_HIT",
                )
                if success:
                    final_r = current_r
                    pos.realized_r_multiple = final_r
                    event = {
                        "event": "TP2_RUNNER_CLOSED",
                        "position_id": pos.position_id,
                        "realized_pnl": pnl,
                        "realized_r": final_r,
                    }
                    events.append(event)
                    self._attribute_outcome(pos, final_r, pnl, True, agent_advisories_cache)
                    continue

            if is_tp1_hit and not pos.is_tp1_reached:
                half_lots = round(pos.current_lot_size / 2.0, 2)
                success, pnl, closed_lots = await self.bridge.close_position(
                    pos.position_id,
                    lot_size=half_lots,
                    reason="TP1_PARTIAL",
                )
                if success:
                    pos.is_tp1_reached = True
                    pos.status = PositionStatus.TP1_HIT
                    pos.stop_loss = pos.entry_price
                    pos.is_break_even_set = True
                    await self.bridge.modify_position(pos.position_id, new_stop_loss=pos.entry_price)
                    events.append({
                        "event": "TP1_PARTIAL_CLOSED",
                        "position_id": pos.position_id,
                        "realized_pnl": pnl,
                        "closed_lots": closed_lots,
                    })

            if current_r >= 1.0 and not pos.is_break_even_set:
                pos.stop_loss = pos.entry_price
                pos.is_break_even_set = True
                pos.status = PositionStatus.BREAK_EVEN
                await self.bridge.modify_position(pos.position_id, new_stop_loss=pos.entry_price)
                events.append({
                    "event": "MOVED_TO_BREAK_EVEN",
                    "position_id": pos.position_id,
                    "new_sl": pos.entry_price,
                })

            if pos.is_tp1_reached and atr_14 > 0:
                trail_distance = atr_14 * 1.5
                if pos.side == OrderSide.BUY:
                    candidate_sl = current_price - trail_distance
                    if candidate_sl > pos.stop_loss:
                        pos.stop_loss = round(candidate_sl, 2)
                        await self.bridge.modify_position(pos.position_id, new_stop_loss=pos.stop_loss)
                else:
                    candidate_sl = current_price + trail_distance
                    if candidate_sl < pos.stop_loss:
                        pos.stop_loss = round(candidate_sl, 2)
                        await self.bridge.modify_position(pos.position_id, new_stop_loss=pos.stop_loss)

            if macro_lockout and current_r < 0.5:
                success, pnl, _ = await self.bridge.close_position(
                    pos.position_id,
                    reason="EMERGENCY_MACRO_LOCKOUT",
                )
                if success:
                    events.append({
                        "event": "EMERGENCY_MACRO_FLATTEN",
                        "position_id": pos.position_id,
                        "realized_pnl": pnl,
                    })

        return events

    def _attribute_outcome(
        self,
        pos: Position,
        realized_r: float,
        realized_pnl: float,
        is_win: bool,
        agent_advisories_cache: Optional[Dict[str, Dict[str, Any]]],
    ):
        winning_side = pos.side.value if is_win else ("SELL" if pos.side == OrderSide.BUY else "BUY")
        advisories = agent_advisories_cache or {}
        self.ledger.attribute_trade_outcome(
            winning_side=winning_side,
            realized_r_multiple=realized_r,
            realized_pnl_usd=realized_pnl,
            agent_advisories=advisories,
            is_win=is_win,
        )
