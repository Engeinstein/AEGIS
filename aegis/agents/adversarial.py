from typing import Dict, Any, Optional, List
from aegis.agents.base import BaseSpecialistAgent
from aegis.schemas.market import MarketSnapshot
from aegis.schemas.advisory import AgentAdvisory, StanceEnum, AdversarialAdvisory
from aegis.llm.prompts import ADVERSARIAL_SYSTEM_PROMPT
from aegis.llm.client import LLMClient


class AdversarialAgent(BaseSpecialistAgent):
    """
    Devil's Advocate (Adversarial) Agent.
    Challenges the prevailing swarm consensus, detects confirmation bias,
    computes risk penalties, and triggers emergency vetos on reckless setups.
    """

    def __init__(self, agent_id: str = "agent_adversarial_v1", llm_client: Optional[LLMClient] = None):
        super().__init__(
            agent_id=agent_id,
            name="Devil's Advocate Adversarial Agent",
            system_prompt=ADVERSARIAL_SYSTEM_PROMPT,
            llm_client=llm_client,
        )

    def _get_schema_type(self) -> str:
        return "Adversarial"

    def build_user_prompt(self, snapshot: MarketSnapshot, cycle_id: str, specialist_advisories: Optional[Dict[str, Any]] = None) -> str:
        adv_summary = ""
        if specialist_advisories:
            for aid, adv in specialist_advisories.items():
                stance = adv.get("stance") if isinstance(adv, dict) else getattr(adv, "stance", "N/A")
                conf = adv.get("confidence") if isinstance(adv, dict) else getattr(adv, "confidence", 0.0)
                reason = adv.get("reasoning_summary") if isinstance(adv, dict) else getattr(adv, "reasoning_summary", "")
                adv_summary += f"- [{aid}] Stance: {stance}, Confidence: {conf:.2f}, Rationale: {reason}\n"

        return f"""
Cycle ID: {cycle_id}
Symbol: {snapshot.symbol}
Bid: {snapshot.current_bid}, Ask: {snapshot.current_ask}
Current Spread: {snapshot.spread:.3f} (Spread Ratio: {snapshot.spread_ratio:.2f}x)
Open Positions Count: {snapshot.open_positions_count}

Specialist Agent Advisories:
{adv_summary or "No specialist proposals yet."}

Challenge these proposals. Return JSON with keys:
"counter_thesis": "string explaining how this trade could fail",
"top_invalidation_risks": ["risk 1", "risk 2", "risk 3"],
"correlation_warning": "optional currency/macro correlation hazard",
"risk_penalty": (0.0 to 0.5),
"should_veto": (boolean, true only if trade is unacceptably reckless),
"reasoning_summary": "adversarial synthesis"
"""

    async def analyze_swarm(self, snapshot: MarketSnapshot, cycle_id: str, specialist_advisories: Dict[str, Any]) -> AdversarialAdvisory:
        """Adversarial evaluation taking all other specialist advisories into account."""
        user_prompt = self.build_user_prompt(snapshot, cycle_id, specialist_advisories)
        try:
            raw_json = await self.llm.generate_json(
                system_prompt=self.system_prompt,
                user_prompt=user_prompt,
                expected_schema_name="Adversarial",
            )
            return self._parse_adversarial_response(raw_json, cycle_id)
        except Exception as e:
            return AdversarialAdvisory(
                cycle_id=cycle_id,
                agent_id=self.agent_id,
                counter_thesis="Adversarial agent failed or timed out.",
                risk_penalty=0.0,
                should_veto=False,
                reasoning_summary=f"Analysis exception: {str(e)}",
            )

    def _parse_adversarial_response(self, raw_json: Dict[str, Any], cycle_id: str) -> AdversarialAdvisory:
        penalty = float(raw_json.get("risk_penalty", 0.05))
        penalty = max(0.0, min(0.5, penalty))
        return AdversarialAdvisory(
            cycle_id=cycle_id,
            agent_id=self.agent_id,
            counter_thesis=raw_json.get("counter_thesis", "Counter-thesis generated."),
            top_invalidation_risks=raw_json.get("top_invalidation_risks", []),
            correlation_warning=raw_json.get("correlation_warning"),
            risk_penalty=penalty,
            should_veto=bool(raw_json.get("should_veto", False)),
            reasoning_summary=raw_json.get("reasoning_summary", "Adversarial critique applied."),
            ttl_seconds=int(raw_json.get("ttl_seconds", 600)),
        )

    def parse_response_to_advisory(self, raw_json: Dict[str, Any], snapshot: MarketSnapshot, cycle_id: str) -> AgentAdvisory:
        adv = self._parse_adversarial_response(raw_json, cycle_id)
        return AgentAdvisory(
            cycle_id=cycle_id,
            agent_id=self.agent_id,
            symbol=snapshot.symbol,
            stance=StanceEnum.NEUTRAL,
            confidence=0.5,
            setup_type="ADVERSARIAL_CRITIQUE",
            risk_penalty=adv.risk_penalty,
            reasoning_summary=adv.reasoning_summary,
            ttl_seconds=adv.ttl_seconds,
            metadata={
                "counter_thesis": adv.counter_thesis,
                "should_veto": adv.should_veto,
                "top_invalidation_risks": adv.top_invalidation_risks,
            },
        )
