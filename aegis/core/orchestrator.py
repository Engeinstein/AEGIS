import asyncio
import uuid
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime
from aegis.config import settings
from aegis.schemas.market import MarketSnapshot, Candle, EconomicEvent
from aegis.schemas.advisory import (
    AgentAdvisory,
    StanceEnum,
    OrderTypeEnum,
    AdversarialAdvisory,
)
from aegis.schemas.order import TradeTicket, Position, OrderStatus
from aegis.schemas.survival import CycleResult
from aegis.core.bus import bus
from aegis.core.state import StateManager
from aegis.survival.ledger import SurvivalLedger
from aegis.risk.governor import RiskGovernor
from aegis.consensus.engine import ConsensusEngine
from aegis.execution.base import BaseExecutionBridge
from aegis.execution.paper import PaperBrokerBridge
from aegis.execution.manager import TradeLifecycleManager
from aegis.agents.macro import MacroAgent
from aegis.agents.technical import TechnicalAgent
from aegis.agents.microstructure import MicrostructureAgent
from aegis.agents.adversarial import AdversarialAgent
from aegis.llm.client import LLMClient


class AegisOrchestrator:
    def __init__(
        self,
        bridge: Optional[BaseExecutionBridge] = None,
        llm_client: Optional[LLMClient] = None,
    ):
        self.llm_client = llm_client or LLMClient()
        self.state_manager = StateManager()
        self.ledger = SurvivalLedger()
        self.risk_governor = RiskGovernor()
        self.consensus_engine = ConsensusEngine(self.ledger)

        if bridge:
            self.bridge = bridge
        elif settings.default_broker == "mt5":
            from aegis.execution.mt5 import MetaTrader5Bridge
            mt5_b = MetaTrader5Bridge()
            self.bridge = mt5_b if mt5_b.connected else PaperBrokerBridge(initial_equity=settings.initial_equity)
        else:
            self.bridge = PaperBrokerBridge(initial_equity=settings.initial_equity)

        self.trade_manager = TradeLifecycleManager(self.bridge, self.ledger)

        self.macro_agent = MacroAgent(llm_client=self.llm_client)
        self.technical_agent = TechnicalAgent(llm_client=self.llm_client)
        self.microstructure_agent = MicrostructureAgent(llm_client=self.llm_client)
        self.adversarial_agent = AdversarialAgent(llm_client=self.llm_client)

        self.cycle_history: List[CycleResult] = []
        self.latest_advisories_cache: Dict[str, Dict[str, Any]] = {}
        self.last_execution_error: Optional[str] = None
        self.pending_tickets: Dict[str, TradeTicket] = {}

    def switch_broker(self, broker_type: str) -> bool:
        """Dynamically switches between Paper simulator and Live MT5 bridge."""
        if broker_type.lower() == "mt5":
            from aegis.execution.mt5 import MetaTrader5Bridge
            mt5_b = MetaTrader5Bridge()
            if mt5_b.connected:
                self.bridge = mt5_b
                self.trade_manager.bridge = mt5_b
                try:
                    import MetaTrader5 as mt5
                    acc = mt5.account_info()
                    if acc and acc.equity > 0:
                        self.risk_governor.sync_equity(acc.equity)
                except Exception:
                    pass
                return True
            return False
        else:
            paper_b = PaperBrokerBridge(initial_equity=settings.initial_equity)
            self.bridge = paper_b
            self.trade_manager.bridge = paper_b
            self.risk_governor.sync_equity(settings.initial_equity)
            return True

    async def run_cycle(
        self,
        symbol: str,
        current_bid: float,
        current_ask: float,
    ) -> CycleResult:
        cycle_id = f"{datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')}_{symbol}"

        equity = await self.bridge.get_account_equity()
        open_positions = await self.bridge.get_open_positions()
        self.risk_governor.update_equity_tracking(equity)

        daily_loss = self.risk_governor.day_start_equity - equity
        daily_dd_pct = (daily_loss / self.risk_governor.day_start_equity) * 100.0 if self.risk_governor.day_start_equity > 0 else 0.0
        total_dd_pct = ((self.risk_governor.peak_equity - equity) / self.risk_governor.peak_equity) * 100.0 if self.risk_governor.peak_equity > 0 else 0.0

        snapshot = self.state_manager.freeze_snapshot(
            symbol=symbol,
            current_bid=current_bid,
            current_ask=current_ask,
            equity=equity,
            daily_dd=daily_dd_pct,
            total_dd=total_dd_pct,
            open_pos_count=len(open_positions),
        )

        participating_agents = ["agent_macro_v1", "agent_technical_v1", "agent_microstructure_v1"]
        self.ledger.apply_idle_decay(participating_agents)

        macro_task = asyncio.create_task(self.macro_agent.analyze(snapshot, cycle_id))
        tech_task = asyncio.create_task(self.technical_agent.analyze(snapshot, cycle_id))
        micro_task = asyncio.create_task(self.microstructure_agent.analyze(snapshot, cycle_id))

        macro_adv, tech_adv, micro_adv = await asyncio.gather(
            macro_task, tech_task, micro_task, return_exceptions=False
        )

        specialist_advisories = {
            self.macro_agent.agent_id: macro_adv.model_dump(),
            self.technical_agent.agent_id: tech_adv.model_dump(),
            self.microstructure_agent.agent_id: micro_adv.model_dump(),
        }

        adv_advisory = await self.adversarial_agent.analyze_swarm(snapshot, cycle_id, specialist_advisories)
        specialist_advisories[self.adversarial_agent.agent_id] = adv_advisory.model_dump()
        self.latest_advisories_cache = specialist_advisories

        net_score, stance, is_actionable, consensus_reason, consensus_audit = self.consensus_engine.compute_consensus(
            advisories=specialist_advisories,
            adversarial_advisory=adv_advisory,
        )

        trade_approved = False
        rejection_reason = None
        ticket: Optional[TradeTicket] = None
        risk_audit: Dict[str, Any] = {}

        if not is_actionable:
            rejection_reason = consensus_reason
            risk_audit["status"] = "FILTERED_AT_CONSENSUS"
        else:
            tech_levels = tech_adv.proposed_levels
            entry_price = current_ask if stance == StanceEnum.LONG else current_bid
            sl = tech_levels.stop_loss if tech_levels else (entry_price - 5.0 if stance == StanceEnum.LONG else entry_price + 5.0)
            tp1 = tech_levels.take_profit_1 if tech_levels else (entry_price + 7.5 if stance == StanceEnum.LONG else entry_price - 7.5)
            tp2 = tech_levels.take_profit_2 if tech_levels else None
            order_type = OrderTypeEnum.LIMIT if micro_adv.metadata.get("recommended_order_type") == "LIMIT" else OrderTypeEnum.MARKET

            approved, r_reason, t_ticket, r_audit = self.risk_governor.evaluate_trade_proposal(
                cycle_id=cycle_id,
                snapshot=snapshot,
                net_score=net_score,
                proposed_stance=stance,
                entry_price=entry_price,
                stop_loss=sl,
                take_profit_1=tp1,
                take_profit_2=tp2,
                order_type=order_type,
                risk_penalty=adv_advisory.risk_penalty,
                agent_votes=specialist_advisories,
            )
            trade_approved = approved
            rejection_reason = r_reason
            ticket = t_ticket
            risk_audit = r_audit

        if trade_approved and ticket:
            # --- PHASE 4: THE ALERTING & PRE-EXECUTION GATE ---
            # Instead of executing directly, we park it in pending_tickets.
            self.pending_tickets[ticket.ticket_id] = ticket
            rejection_reason = "PENDING MANUAL APPROVAL"
            # Broadcast alert to UI/Webhooks
            await bus.publish("trade_alert", ticket.model_dump(mode="json"))
            self.last_execution_error = None
            
        result = CycleResult(
            cycle_id=cycle_id,
            timestamp=datetime.utcnow(),
            symbol=symbol,
            snapshot_price=current_bid,
            macro_regime=str(macro_adv.metadata.get("regime", "NEUTRAL")),
            consensus_net_score=net_score,
            consensus_threshold=settings.consensus_threshold,
            trade_approved=trade_approved,
            rejection_reason=rejection_reason,
            ticket_id=ticket.ticket_id if ticket else None,
            agent_advisories=specialist_advisories,
            risk_governor_audit=risk_audit,
        )

        self.cycle_history.append(result)
        if len(self.cycle_history) > 200:
            self.cycle_history.pop(0)

        # Save state to database asynchronously
        try:
            from aegis.db.persistence import save_cycle_async, save_ticket_async, save_system_state_async
            save_cycle_async(result)
            if ticket:
                save_ticket_async(ticket)
            # Persist RiskGovernor high-water mark and start boundaries
            save_system_state_async("risk_peak_equity", {"value": self.risk_governor.peak_equity})
            save_system_state_async("risk_day_start_equity", {
                "value": self.risk_governor.day_start_equity,
                "date": self.risk_governor.last_equity_update_date.isoformat() if self.risk_governor.last_equity_update_date else None
            })
        except Exception as ex_save:
            print(f"[Orchestrator] Warning: Failed to persist cycle state: {ex_save}")

        await bus.publish("cycle_completed", result.model_dump())
        return result

    async def approve_pending_ticket(self, ticket_id: str) -> Tuple[bool, str]:
        """Manually approve a pending TradeTicket and route it to the broker."""
        if ticket_id not in self.pending_tickets:
            return False, "Ticket not found or already processed."
        
        ticket = self.pending_tickets.pop(ticket_id)
        success, err, pos = await self.bridge.place_order(ticket)
        
        from aegis.db.persistence import save_ticket_async
        if not success:
            ticket.status = OrderStatus.REJECTED
            save_ticket_async(ticket)
            self.last_execution_error = err
            return False, f"Execution failed: {err}"
            
        ticket.status = OrderStatus.FILLED
        save_ticket_async(ticket)
        self.last_execution_error = None
        return True, f"Trade {ticket_id} executed successfully."

    async def reject_pending_ticket(self, ticket_id: str) -> Tuple[bool, str]:
        """Manually reject a pending TradeTicket."""
        if ticket_id not in self.pending_tickets:
            return False, "Ticket not found or already processed."
        
        ticket = self.pending_tickets.pop(ticket_id)
        ticket.status = OrderStatus.REJECTED
        from aegis.db.persistence import save_ticket_async
        save_ticket_async(ticket)
        return True, f"Trade {ticket_id} manually rejected."

    async def update_tick_feed(self, symbol: str, bid: float, ask: float, atr: float = 1.5) -> List[Dict[str, Any]]:
        macro_lockout = False
        if self.latest_advisories_cache.get("agent_macro_v1"):
            macro_lockout = self.latest_advisories_cache["agent_macro_v1"].get("metadata", {}).get("lockout_active", False)

        events = await self.trade_manager.update_tick(
            symbol=symbol,
            current_bid=bid,
            current_ask=ask,
            atr_14=atr,
            macro_lockout=macro_lockout,
            agent_advisories_cache=self.latest_advisories_cache,
        )
        for ev in events:
            await bus.publish("trade_lifecycle_event", ev)
        return events
