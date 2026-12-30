from typing import Dict, Any, Optional
from aegis.agents.base import BaseSpecialistAgent
from aegis.schemas.market import MarketSnapshot
from aegis.schemas.advisory import AgentAdvisory, StanceEnum, OrderTypeEnum
from aegis.llm.prompts import MICROSTRUCTURE_SYSTEM_PROMPT
from aegis.llm.client import LLMClient


class MicrostructureAgent(BaseSpecialistAgent):
    """
    Microstructure & Volatility Specialist Agent.
    Evaluates spread expansion, order book balance, session liquidity, and optimal execution style.
    """

    def __init__(self, agent_id: str = "agent_microstructure_v1", llm_client: Optional[LLMClient] = None):
        super().__init__(
            agent_id=agent_id,
            name="Microstructure & Volatility Agent",
            system_prompt=MICROSTRUCTURE_SYSTEM_PROMPT,
            llm_client=llm_client,
        )

    def _get_schema_type(self) -> str:
        return "Microstructure"

    def build_user_prompt(self, snapshot: MarketSnapshot, cycle_id: str) -> str:
        return f"""
Cycle ID: {cycle_id}
Symbol: {snapshot.symbol}
Bid: {snapshot.current_bid}, Ask: {snapshot.current_ask}
Current Spread: {snapshot.spread:.3f}
Rolling Median Spread: {snapshot.rolling_median_spread:.3f}
Spread Ratio: {snapshot.spread_ratio:.2f}x
Session: {snapshot.session.session_name} (Liquidity: {snapshot.session.session_liquidity})
ATR14: {snapshot.indicators_m15.atr_14}

Analyze liquidity and return JSON with keys:
"symbol": "{snapshot.symbol}",
"execution_quality_score": (0.0 to 1.0),
"slippage_risk": "LOW" / "MEDIUM" / "HIGH",
"recommended_order_type": "LIMIT" / "MARKET",
"spread_acceptable": (boolean),
"session_liquidity_regime": "ACTIVE" / "THIN" / "ROLLOVER",
"confidence": (0.0 to 1.0),
"reasoning_summary": "concise execution rationale"
"""

    def parse_response_to_advisory(self, raw_json: Dict[str, Any], snapshot: MarketSnapshot, cycle_id: str) -> AgentAdvisory:
        eq_score = float(raw_json.get("execution_quality_score", 0.9))
        spread_ok = bool(raw_json.get("spread_acceptable", snapshot.spread_ratio <= 1.5))
        order_type_str = raw_json.get("recommended_order_type", "LIMIT")
        order_type = OrderTypeEnum.LIMIT if order_type_str == "LIMIT" else OrderTypeEnum.MARKET

        # Stance determination
        if not spread_ok or snapshot.spread_ratio > 1.5:
            stance = StanceEnum.ABSTAIN
            conf = 0.9
            reason = f"Execution blocked: Spread ratio {snapshot.spread_ratio:.2f}x exceeds threshold 1.5x."
        else:
            stance_val = raw_json.get("stance", "LONG")
            stance = StanceEnum(stance_val) if stance_val in StanceEnum.__members__ else StanceEnum.LONG
            conf = float(raw_json.get("confidence", 0.85))
            reason = raw_json.get("reasoning_summary", f"Execution quality score: {eq_score:.2f}")

        return AgentAdvisory(
            cycle_id=cycle_id,
            agent_id=self.agent_id,
            symbol=snapshot.symbol,
            stance=stance,
            confidence=conf,
            setup_type="MICROSTRUCTURE_VALIDATION",
            reasoning_summary=reason,
            ttl_seconds=int(raw_json.get("ttl_seconds", 300)),
            metadata={
                "execution_quality_score": eq_score,
                "slippage_risk": raw_json.get("slippage_risk", "LOW"),
                "recommended_order_type": order_type.value,
                "spread_acceptable": spread_ok,
            },
        )
