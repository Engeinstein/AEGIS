from typing import Dict, Any, Optional
from aegis.agents.base import BaseSpecialistAgent
from aegis.schemas.market import MarketSnapshot
from aegis.schemas.advisory import AgentAdvisory, StanceEnum, MacroRegimeEnum
from aegis.llm.prompts import MACRO_SYSTEM_PROMPT
from aegis.llm.client import LLMClient


class MacroAgent(BaseSpecialistAgent):
    """
    Macro & Fundamental Specialist Agent.
    Evaluates global macro regime, economic catalysts, and lockout windows.
    """

    def __init__(self, agent_id: str = "agent_macro_v1", llm_client: Optional[LLMClient] = None):
        super().__init__(
            agent_id=agent_id,
            name="Macro & Fundamental Agent",
            system_prompt=MACRO_SYSTEM_PROMPT,
            llm_client=llm_client,
        )

    def _get_schema_type(self) -> str:
        return "Macro"

    def build_user_prompt(self, snapshot: MarketSnapshot, cycle_id: str) -> str:
        events_str = "\n".join([
            f"- {e.currency} {e.name} (Impact: {e.impact}) in {e.minutes_until_event:.1f} mins"
            for e in snapshot.upcoming_events[:5]
        ]) or "No high-impact events scheduled within next 4 hours."

        news_str = "\n".join([
            f"- [{n.sentiment_label}] {n.title} (Score: {n.sentiment_score:.2f})"
            for n in snapshot.news_sentiment[:5]
        ]) or "No recent macro news available."

        macro_str = "\n".join([
            f"- {m.name}: {m.value}"
            for m in snapshot.macro_indicators
        ]) or "No macro indicators available."

        return f"""
Cycle ID: {cycle_id}
Symbol: {snapshot.symbol}
Current Bid: {snapshot.current_bid}, Ask: {snapshot.current_ask}

Upcoming Economic Events:
{events_str}

Macro News Sentiment:
{news_str}

Macro Indicators (Treasury/CPI):
{macro_str}

Session: {snapshot.session.session_name} (Liquidity: {snapshot.session.session_liquidity})
Current Daily Drawdown: {snapshot.current_daily_drawdown_pct:.2f}%

Analyze the macroeconomic environment and return valid JSON with keys:
"regime" (one of "RISK_ON", "RISK_OFF", "EVENT_LOCKOUT", "NEUTRAL"),
"catalyst_window_active" (boolean),
"lockout_active" (boolean),
"directional_bias" ("LONG", "SHORT", "NEUTRAL", "ABSTAIN"),
"confidence" (0.0 to 1.0),
"reasoning_summary" (concise explanation).
"""

    def parse_response_to_advisory(self, raw_json: Dict[str, Any], snapshot: MarketSnapshot, cycle_id: str) -> AgentAdvisory:
        regime_str = raw_json.get("regime", "NEUTRAL")
        lockout = raw_json.get("lockout_active", False)
        bias_str = raw_json.get("directional_bias", "NEUTRAL")
        conf = float(raw_json.get("confidence", 0.5))

        # Check for proximity to Tier-1 event
        for ev in snapshot.upcoming_events:
            if ev.impact in ("HIGH", "TIER_1") and 0 <= ev.minutes_until_event <= 15.0:
                lockout = True
                regime_str = "EVENT_LOCKOUT"
                bias_str = "ABSTAIN"
                conf = 1.0

        stance = StanceEnum(bias_str) if bias_str in StanceEnum.__members__ else StanceEnum.NEUTRAL
        if lockout:
            stance = StanceEnum.ABSTAIN

        return AgentAdvisory(
            cycle_id=cycle_id,
            agent_id=self.agent_id,
            symbol=snapshot.symbol,
            stance=stance,
            confidence=conf,
            setup_type="MACRO_REGIME_FILTER",
            reasoning_summary=raw_json.get("reasoning_summary", f"Macro Regime: {regime_str}"),
            ttl_seconds=int(raw_json.get("ttl_seconds", 1800)),
            metadata={
                "regime": regime_str,
                "lockout_active": lockout,
                "catalyst_description": raw_json.get("catalyst_description", ""),
            },
        )
