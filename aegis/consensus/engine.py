from typing import Dict, List, Optional, Tuple, Any
from aegis.config import settings
from aegis.schemas.advisory import (
    AgentAdvisory,
    StanceEnum,
    MacroRegimeEnum,
    MacroAdvisory,
    AdversarialAdvisory,
)
from aegis.survival.ledger import SurvivalLedger


class ConsensusEngine:
    """
    Deterministic Consensus Engine.
    Weighs specialist agent advisories by earned survival weights,
    deducts adversarial risk penalties, checks macro lockout conditions,
    and resolves conflicting directional theses.
    """

    def __init__(self, ledger: SurvivalLedger):
        self.ledger = ledger

    def compute_consensus(
        self,
        advisories: Dict[str, Any],
        adversarial_advisory: Optional[AdversarialAdvisory] = None,
    ) -> Tuple[float, StanceEnum, bool, Optional[str], Dict[str, Any]]:
        """
        Calculates NetScore = [sum(w_i * s_i * c_i) / sum(w_i)] - RiskPenalty
        Returns:
            (net_score, final_stance, is_actionable, reason, audit_breakdown)
        """
        audit: Dict[str, Any] = {
            "agent_weights": {},
            "agent_contributions": {},
            "total_weight": 0.0,
            "raw_score": 0.0,
            "risk_penalty": 0.0,
            "net_score": 0.0,
        }

        # 1. Macro Lockout Check
        macro_adv = advisories.get("agent_macro_v1")
        if macro_adv:
            regime = macro_adv.get("regime") if isinstance(macro_adv, dict) else getattr(macro_adv, "regime", None)
            lockout = macro_adv.get("lockout_active") if isinstance(macro_adv, dict) else getattr(macro_adv, "lockout_active", False)
            if regime == MacroRegimeEnum.EVENT_LOCKOUT or regime == "EVENT_LOCKOUT" or lockout:
                return 0.0, StanceEnum.NEUTRAL, False, "VETO: Macro event lockout is active", audit

        # 2. Weighted Sum of Specialist Agents
        weighted_sum = 0.0
        total_weight = 0.0

        for agent_id, adv in advisories.items():
            if agent_id == "agent_adversarial_v1":
                continue # Handled as penalty

            weight = self.ledger.get_voting_weight(agent_id)
            stance_val = adv.get("stance") if isinstance(adv, dict) else getattr(adv, "stance", StanceEnum.NEUTRAL)
            conf = float(adv.get("confidence", 0.0) if isinstance(adv, dict) else getattr(adv, "confidence", 0.0))

            # Stance scalar
            if stance_val in (StanceEnum.LONG, "LONG"):
                s_i = 1.0
            elif stance_val in (StanceEnum.SHORT, "SHORT"):
                s_i = -1.0
            else:
                s_i = 0.0

            contribution = weight * s_i * conf
            weighted_sum += contribution
            total_weight += weight

            audit["agent_weights"][agent_id] = weight
            audit["agent_contributions"][agent_id] = {
                "stance": str(stance_val),
                "confidence": conf,
                "weight": weight,
                "contribution": contribution,
            }

        audit["total_weight"] = total_weight

        if total_weight <= 0.0:
            return 0.0, StanceEnum.NEUTRAL, False, "REJECT: No active agent voting weight available", audit

        raw_score = weighted_sum / total_weight
        audit["raw_score"] = raw_score

        # 3. Adversarial Devil's Advocate Review
        risk_penalty = 0.0
        if adversarial_advisory:
            if adversarial_advisory.should_veto:
                audit["veto"] = True
                return 0.0, StanceEnum.NEUTRAL, False, f"VETO: Devil's Advocate vetoed: {adversarial_advisory.counter_thesis}", audit
            risk_penalty = float(adversarial_advisory.risk_penalty)

        audit["risk_penalty"] = risk_penalty

        # Apply penalty towards 0.0
        if raw_score > 0:
            net_score = max(0.0, raw_score - risk_penalty)
        elif raw_score < 0:
            net_score = min(0.0, raw_score + risk_penalty)
        else:
            net_score = 0.0

        audit["net_score"] = net_score

        # 4. Threshold Evaluation
        threshold = settings.consensus_threshold
        if net_score >= threshold:
            return net_score, StanceEnum.LONG, True, f"LONG consensus met (NetScore: {net_score:.2f} >= {threshold:.2f})", audit
        elif net_score <= -threshold:
            return net_score, StanceEnum.SHORT, True, f"SHORT consensus met (NetScore: {net_score:.2f} <= -{threshold:.2f})", audit
        else:
            return net_score, StanceEnum.NEUTRAL, False, f"Neutral / Indecisive consensus (NetScore: {net_score:.2f} < threshold {threshold:.2f})", audit
