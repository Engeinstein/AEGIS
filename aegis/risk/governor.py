from typing import Dict, Any, Optional, Tuple
import math
import uuid
from datetime import datetime
from aegis.config import settings
from aegis.schemas.market import MarketSnapshot
from aegis.schemas.advisory import StanceEnum, OrderTypeEnum
from aegis.schemas.order import TradeTicket, OrderSide, OrderStatus


class RiskGovernor:
    def __init__(self):
        self.is_safe_mode: bool = False
        self.safe_mode_reason: Optional[str] = None
        self.peak_equity: float = settings.initial_equity
        self.day_start_equity: float = settings.initial_equity
        self.current_day: int = datetime.utcnow().day

    def sync_equity(self, current_equity: float):
        """Synchronizes day start and peak equity to real broker balance."""
        if current_equity > 0:
            self.day_start_equity = current_equity
            self.peak_equity = current_equity
            self.is_safe_mode = False
            self.safe_mode_reason = None

    def update_equity_tracking(self, current_equity: float):
        now_day = datetime.utcnow().day
        if now_day != self.current_day:
            self.current_day = now_day
            self.day_start_equity = current_equity

        if current_equity > self.peak_equity:
            self.peak_equity = current_equity

        total_dd_pct = ((self.peak_equity - current_equity) / self.peak_equity) * 100.0 if self.peak_equity > 0 else 0.0
        if total_dd_pct >= settings.max_total_drawdown_pct:
            self.is_safe_mode = True
            self.safe_mode_reason = f"MAX_TOTAL_DRAWDOWN_BREACH: {total_dd_pct:.2f}% >= {settings.max_total_drawdown_pct}%"

    def reset_safe_mode(self, admin_key: str) -> bool:
        if admin_key == "RESET_CONFIRMED":
            self.is_safe_mode = False
            self.safe_mode_reason = None
            return True
        return False

    def evaluate_trade_proposal(
        self,
        cycle_id: str,
        snapshot: MarketSnapshot,
        net_score: float,
        proposed_stance: StanceEnum,
        entry_price: float,
        stop_loss: float,
        take_profit_1: float,
        take_profit_2: Optional[float],
        order_type: OrderTypeEnum,
        risk_penalty: float,
        agent_votes: Dict[str, Any],
        contract_size: float = 100.0,
    ) -> Tuple[bool, Optional[str], Optional[TradeTicket], Dict[str, Any]]:
        audit_trail: Dict[str, Any] = {
            "cycle_id": cycle_id,
            "net_score": net_score,
            "current_equity": snapshot.current_equity,
            "peak_equity": self.peak_equity,
            "day_start_equity": self.day_start_equity,
            "spread": snapshot.spread,
            "spread_ratio": snapshot.spread_ratio,
        }

        if self.is_safe_mode:
            reason = f"REJECTED: System is in SAFE_MODE ({self.safe_mode_reason})"
            audit_trail["decision"] = "REJECT"
            audit_trail["reason"] = reason
            return False, reason, None, audit_trail

        daily_loss = self.day_start_equity - snapshot.current_equity
        daily_dd_pct = (daily_loss / self.day_start_equity) * 100.0 if self.day_start_equity > 0 else 0.0
        audit_trail["daily_drawdown_pct"] = daily_dd_pct

        if daily_dd_pct >= settings.max_daily_drawdown_pct:
            reason = f"REJECTED: Daily drawdown limit breached ({daily_dd_pct:.2f}% >= {settings.max_daily_drawdown_pct}%)"
            audit_trail["decision"] = "REJECT"
            audit_trail["reason"] = reason
            return False, reason, None, audit_trail

        total_dd_pct = ((self.peak_equity - snapshot.current_equity) / self.peak_equity) * 100.0 if self.peak_equity > 0 else 0.0
        audit_trail["total_drawdown_pct"] = total_dd_pct

        if total_dd_pct >= settings.max_total_drawdown_pct:
            self.is_safe_mode = True
            self.safe_mode_reason = f"MAX_TOTAL_DRAWDOWN_BREACH: {total_dd_pct:.2f}%"
            reason = f"REJECTED: Total max drawdown limit breached ({total_dd_pct:.2f}% >= {settings.max_total_drawdown_pct}%)"
            audit_trail["decision"] = "REJECT"
            audit_trail["reason"] = reason
            return False, reason, None, audit_trail

        if snapshot.spread_ratio > settings.max_spread_ratio:
            reason = f"REJECTED: Spread excessive ({snapshot.spread_ratio:.2f}x > {settings.max_spread_ratio}x rolling median)"
            audit_trail["decision"] = "REJECT"
            audit_trail["reason"] = reason
            return False, reason, None, audit_trail

        sl_distance = abs(entry_price - stop_loss)
        if sl_distance <= 0 or math.isclose(entry_price, stop_loss):
            reason = "REJECTED: Invalid Stop Loss geometry (SL is equal to or exceeds entry price)"
            audit_trail["decision"] = "REJECT"
            audit_trail["reason"] = reason
            return False, reason, None, audit_trail

        side = OrderSide.BUY if proposed_stance == StanceEnum.LONG else OrderSide.SELL
        if side == OrderSide.BUY and stop_loss >= entry_price:
            reason = f"REJECTED: Long trade stop loss ({stop_loss}) must be below entry ({entry_price})"
            audit_trail["decision"] = "REJECT"
            audit_trail["reason"] = reason
            return False, reason, None, audit_trail

        if side == OrderSide.SELL and stop_loss <= entry_price:
            reason = f"REJECTED: Short trade stop loss ({stop_loss}) must be above entry ({entry_price})"
            audit_trail["decision"] = "REJECT"
            audit_trail["reason"] = reason
            return False, reason, None, audit_trail

        # --- PHASE 3: ENFORCE STRICT 1:5 RISK TO REWARD (R:R) ---
        target_rr = 5.0
        tp1_distance = abs(take_profit_1 - entry_price)
        current_rr = tp1_distance / sl_distance if sl_distance > 0 else 0
        
        if current_rr < target_rr:
            # Forcefully adjust Take Profit to ensure exactly 1:5 minimum R:R
            if side == OrderSide.BUY:
                take_profit_1 = round(entry_price + (sl_distance * target_rr), 3)
            else:
                take_profit_1 = round(entry_price - (sl_distance * target_rr), 3)
            
            # If TP2 exists, ensure it is further than TP1 (e.g., 1:10 RR)
            if take_profit_2 is not None:
                if side == OrderSide.BUY and take_profit_2 <= take_profit_1:
                    take_profit_2 = round(entry_price + (sl_distance * (target_rr * 2)), 3)
                elif side == OrderSide.SELL and take_profit_2 >= take_profit_1:
                    take_profit_2 = round(entry_price - (sl_distance * (target_rr * 2)), 3)
            
            audit_trail["rr_adjustment"] = f"Forced TP1 to {take_profit_1} to meet 1:5 R:R minimum"

        score_abs = abs(net_score)
        threshold = settings.consensus_threshold
        scale = max(0.5, min(2.0, score_abs / threshold))
        calculated_risk_pct = settings.base_risk_per_trade_pct * scale
        risk_pct = max(settings.min_risk_per_trade_pct, min(settings.max_risk_per_trade_pct, calculated_risk_pct))

        risk_usd = (snapshot.current_equity * (risk_pct / 100.0))
        lot_size = risk_usd / (sl_distance * contract_size)
        lot_size = round(max(0.01, lot_size), 2)

        audit_trail["risk_pct"] = risk_pct
        audit_trail["risk_usd"] = risk_usd
        audit_trail["lot_size"] = lot_size
        audit_trail["decision"] = "APPROVE"

        ticket = TradeTicket(
            ticket_id=f"ticket_{uuid.uuid4().hex[:10]}",
            cycle_id=cycle_id,
            symbol=snapshot.symbol,
            side=side,
            order_type=order_type,
            entry_price=entry_price,
            lot_size=lot_size,
            stop_loss=stop_loss,
            take_profit_1=take_profit_1,
            take_profit_2=take_profit_2,
            risk_usd=risk_usd,
            risk_pct=risk_pct,
            net_score=net_score,
            status=OrderStatus.PENDING,
            agent_votes=agent_votes,
            risk_penalty=risk_penalty,
            notes=f"Approved by Risk Governor with {risk_pct:.2f}% risk.",
        )

        return True, None, ticket, audit_trail
