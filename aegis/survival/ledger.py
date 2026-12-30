from typing import Dict, List, Optional, Any
from datetime import datetime
import numpy as np
from aegis.config import settings
from aegis.schemas.survival import AgentHealthRecord, AgentStatus
from aegis.schemas.advisory import StanceEnum


class SurvivalLedger:
    def __init__(self):
        self.records: Dict[str, AgentHealthRecord] = {}
        self._initialize_default_roster()

    def _initialize_default_roster(self):
        default_agents = [
            ("agent_macro_v1", "Macro Fundamental Agent"),
            ("agent_technical_v1", "Market Structure Technical Agent"),
            ("agent_microstructure_v1", "Microstructure Volatility Agent"),
            ("agent_adversarial_v1", "Devils Advocate Adversarial Agent"),
        ]
        for agent_id, name in default_agents:
            if agent_id not in self.records:
                self.records[agent_id] = AgentHealthRecord(
                    agent_id=agent_id,
                    name=name,
                    version="1.0.0",
                    status=AgentStatus.ACTIVE,
                    health=settings.initial_agent_health,
                    weight=1.0,
                    history=[],
                )

    def get_agent_record(self, agent_id: str) -> Optional[AgentHealthRecord]:
        return self.records.get(agent_id)

    def get_all_records(self) -> Dict[str, AgentHealthRecord]:
        return self.records

    def get_voting_weight(self, agent_id: str) -> float:
        record = self.records.get(agent_id)
        if not record or record.status in (AgentStatus.ARCHIVED, AgentStatus.MUTATED_SHADOW):
            return 0.0
        if record.status == AgentStatus.PROBATION:
            return settings.probation_weight
        return record.weight

    def apply_idle_decay(self, participating_agent_ids: List[str]):
        for agent_id, record in self.records.items():
            if record.status == AgentStatus.ARCHIVED:
                continue
            record.health = max(0.0, record.health - settings.idle_decay_per_cycle)
            self._update_lifecycle_state(record)
        
        from aegis.db.persistence import save_ledger_state_async
        save_ledger_state_async(self.records)

    def attribute_trade_outcome(
        self,
        winning_side: Optional[str],
        realized_r_multiple: float,
        realized_pnl_usd: float,
        agent_advisories: Dict[str, Any],
        is_win: bool,
    ):
        for agent_id, record in self.records.items():
            advisory = agent_advisories.get(agent_id)
            if not advisory:
                continue
            stance = advisory.get("stance", StanceEnum.NEUTRAL.value)
            confidence = float(advisory.get("confidence", 0.0))

            if record.status == AgentStatus.MUTATED_SHADOW:
                self._record_shadow_trade(record, stance, winning_side, realized_r_multiple)
                continue
            if record.status == AgentStatus.ARCHIVED:
                continue

            voted_long = stance in (StanceEnum.LONG.value, StanceEnum.LONG)
            voted_short = stance in (StanceEnum.SHORT.value, StanceEnum.SHORT)
            is_winner = ((winning_side == "BUY" and voted_long) or (winning_side == "SELL" and voted_short))
            is_loser = ((winning_side == "BUY" and voted_short) or (winning_side == "SELL" and voted_long) or (not is_win and (voted_long or voted_short)))

            record.total_trades_participated += 1
            if is_win and is_winner:
                health_gain = max(0.0, realized_r_multiple) * confidence * 10.0
                record.health = min(200.0, record.health + health_gain)
                record.winning_trades += 1
                record.consecutive_losses = 0
                record.realized_pnl_usd += realized_pnl_usd
                record.cumulative_r_multiple += realized_r_multiple
                r_entry = realized_r_multiple
            elif is_loser:
                health_loss = max(1.0, abs(realized_r_multiple)) * confidence * 15.0
                record.health = max(0.0, record.health - health_loss)
                record.losing_trades += 1
                record.consecutive_losses += 1
                record.realized_pnl_usd += realized_pnl_usd
                record.cumulative_r_multiple += realized_r_multiple
                r_entry = realized_r_multiple
            else:
                r_entry = 0.0

            record.history.append({
                "timestamp": datetime.utcnow().isoformat(),
                "r_multiple": r_entry,
                "pnl": realized_pnl_usd if (is_winner or is_loser) else 0.0,
                "health_after": record.health,
                "confidence": confidence,
            })
            self._recalculate_metrics(record)
            self._update_lifecycle_state(record)
        
        from aegis.db.persistence import save_ledger_state_async
        save_ledger_state_async(self.records)

    def attribute_veto_outcome(self, agent_id: str, trade_saved_from_loss: bool):
        record = self.records.get(agent_id)
        if not record or record.status == AgentStatus.ARCHIVED:
            return
        if trade_saved_from_loss:
            record.health = min(200.0, record.health + 5.0)
            record.history.append({"timestamp": datetime.utcnow().isoformat(), "event": "VETO_BONUS", "health_after": record.health})
            self._recalculate_metrics(record)
            self._update_lifecycle_state(record)
        
        from aegis.db.persistence import save_ledger_state_async
        save_ledger_state_async(self.records)

    def _recalculate_metrics(self, record: AgentHealthRecord):
        if not record.history:
            return
        r_multiples = [h["r_multiple"] for h in record.history if "r_multiple" in h]
        if not r_multiples:
            return
        r_arr = np.array(r_multiples)
        mean_r = np.mean(r_arr)
        downside = r_arr[r_arr < 0]
        downside_dev = np.std(downside) if len(downside) > 0 else 0.001
        record.sortino_ratio = float(mean_r / downside_dev) if downside_dev > 0 else 0.0
        gains = np.sum(r_arr[r_arr > 0])
        losses = abs(np.sum(r_arr[r_arr < 0]))
        record.profit_factor = float(gains / losses) if losses > 0 else float(gains)
        health_factor = record.health / 100.0
        sortino_multiplier = 1.0 + max(-0.5, min(0.5, record.sortino_ratio * 0.2))
        record.weight = float(np.clip(health_factor * sortino_multiplier, settings.active_weight_min, settings.active_weight_max))
        record.last_updated = datetime.utcnow()

    def _update_lifecycle_state(self, record: AgentHealthRecord):
        if record.health <= 0.0:
            record.status = AgentStatus.ARCHIVED
            record.weight = settings.archived_weight
            self._spawn_mutated_shadow_clone(record)
            return
        recent = record.history[-settings.probation_lookback:] if len(record.history) >= 10 else []
        if recent:
            recent_r = [h.get("r_multiple", 0.0) for h in recent]
            if np.mean(recent_r) < -0.2 and record.consecutive_losses >= 3:
                record.status = AgentStatus.PROBATION
                record.weight = settings.probation_weight
                return
        if record.health > 50.0 and record.status == AgentStatus.PROBATION:
            record.status = AgentStatus.ACTIVE

    def _spawn_mutated_shadow_clone(self, parent: AgentHealthRecord):
        mutated_id = f"{parent.agent_id}_mutated"
        if mutated_id not in self.records:
            self.records[mutated_id] = AgentHealthRecord(
                agent_id=mutated_id,
                name=f"{parent.name} (Shadow)",
                version="1.1.0-shadow",
                status=AgentStatus.MUTATED_SHADOW,
                health=100.0,
                weight=0.0,
                history=[],
            )

    def _record_shadow_trade(self, record: AgentHealthRecord, stance: str, winning_side: Optional[str], realized_r: float):
        record.shadow_trades_count += 1
        is_aligned = ((winning_side == "BUY" and stance == StanceEnum.LONG.value) or (winning_side == "SELL" and stance == StanceEnum.SHORT.value))
        if is_aligned and realized_r > 0:
            record.shadow_positive_expectancy_count += 1
        if record.shadow_trades_count >= settings.shadow_probation_requirement:
            if (record.shadow_positive_expectancy_count / record.shadow_trades_count) >= 0.55:
                record.status = AgentStatus.ACTIVE
                record.weight = 1.0
                record.health = 100.0
