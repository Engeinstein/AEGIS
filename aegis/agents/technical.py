from typing import Dict, Any, Optional, List
from aegis.agents.base import BaseSpecialistAgent
from aegis.schemas.market import MarketSnapshot
from aegis.schemas.advisory import AgentAdvisory, StanceEnum, ProposedLevels
from aegis.llm.prompts import TECHNICAL_SYSTEM_PROMPT
from aegis.llm.client import LLMClient


class TechnicalAgent(BaseSpecialistAgent):
    """
    Market Structure & Technical Specialist Agent.
    Evaluates multi-timeframe candles, liquidity sweeps, EMA structure, and invalidation levels.
    """

    def __init__(self, agent_id: str = "agent_technical_v1", llm_client: Optional[LLMClient] = None):
        super().__init__(
            agent_id=agent_id,
            name="Market Structure & Technical Agent",
            system_prompt=TECHNICAL_SYSTEM_PROMPT,
            llm_client=llm_client,
        )

    def _get_schema_type(self) -> str:
        return "Technical"

    def build_user_prompt(self, snapshot: MarketSnapshot, cycle_id: str) -> str:
        ind_m15 = snapshot.indicators_m15
        ind_h1 = snapshot.indicators_h1

        return f"""
Cycle ID: {cycle_id}
Symbol: {snapshot.symbol}
Bid: {snapshot.current_bid}, Ask: {snapshot.current_ask}
M15 Indicators:
- EMA20: {ind_m15.ema_20}, EMA50: {ind_m15.ema_50}, EMA200: {ind_m15.ema_200}
- RSI14: {ind_m15.rsi_14}, ATR14: {ind_m15.atr_14}
- Swing High: {ind_m15.swing_high}, Swing Low: {ind_m15.swing_low}
- Liquidity Sweep Detected: {ind_m15.liquidity_sweep_detected} ({ind_m15.sweep_direction})

H1 Indicators:
- EMA50: {ind_h1.ema_50}, EMA200: {ind_h1.ema_200}, Trend: {"BULLISH" if ind_h1.ema_50 and ind_h1.ema_200 and ind_h1.ema_50 > ind_h1.ema_200 else "BEARISH"}

Analyze technical structure and return JSON with keys:
"symbol": "{snapshot.symbol}",
"timeframe": "M15",
"stance": "LONG" / "SHORT" / "NEUTRAL",
"confidence": (0.0 to 1.0),
"setup_type": (e.g. "LIQUIDITY_SWEEP_RECLAIM", "TREND_CONTINUATION_PULLBACK"),
"proposed_levels": {{
    "entry_zone": [min_entry, max_entry],
    "stop_loss": sl_price,
    "take_profit_1": tp1_price,
    "take_profit_2": tp2_price
}},
"invalidation_condition": "e.g. M15 candle close below SL",
"reasoning_summary": "concise technical rationale"
"""

    def parse_response_to_advisory(self, raw_json: Dict[str, Any], snapshot: MarketSnapshot, cycle_id: str) -> AgentAdvisory:
        stance_str = raw_json.get("stance", "NEUTRAL")
        stance = StanceEnum(stance_str) if stance_str in StanceEnum.__members__ else StanceEnum.NEUTRAL
        conf = float(raw_json.get("confidence", 0.5))

        levels_data = raw_json.get("proposed_levels", {})
        bid = snapshot.current_bid

        # Default fallback levels if LLM omitted or malformed
        entry_zone = levels_data.get("entry_zone", [round(bid - 0.5, 2), round(bid + 0.5, 2)])
        if stance == StanceEnum.LONG:
            sl = float(levels_data.get("stop_loss", round(bid - 5.0, 2)))
            tp1 = float(levels_data.get("take_profit_1", round(bid + 7.5, 2)))
            tp2 = float(levels_data.get("take_profit_2", round(bid + 15.0, 2))) if levels_data.get("take_profit_2") else None
            # Enforce long invariant: sl < entry
            if sl >= bid:
                sl = round(bid - 5.0, 2)
            if tp1 <= bid:
                tp1 = round(bid + 7.5, 2)
        elif stance == StanceEnum.SHORT:
            sl = float(levels_data.get("stop_loss", round(bid + 5.0, 2)))
            tp1 = float(levels_data.get("take_profit_1", round(bid - 7.5, 2)))
            tp2 = float(levels_data.get("take_profit_2", round(bid - 15.0, 2))) if levels_data.get("take_profit_2") else None
            # Enforce short invariant: sl > entry
            if sl <= bid:
                sl = round(bid + 5.0, 2)
            if tp1 >= bid:
                tp1 = round(bid - 7.5, 2)
        else:
            sl = round(bid - 5.0, 2)
            tp1 = round(bid + 7.5, 2)
            tp2 = None

        proposed_levels = ProposedLevels(
            entry_zone=entry_zone,
            stop_loss=sl,
            take_profit_1=tp1,
            take_profit_2=tp2,
        )

        return AgentAdvisory(
            cycle_id=cycle_id,
            agent_id=self.agent_id,
            symbol=snapshot.symbol,
            timeframe=raw_json.get("timeframe", "M15"),
            stance=stance,
            confidence=conf,
            setup_type=raw_json.get("setup_type", "TECHNICAL_STRUCTURE"),
            proposed_levels=proposed_levels,
            invalidation_condition=raw_json.get("invalidation_condition", f"Candle close past {sl}"),
            reasoning_summary=raw_json.get("reasoning_summary", "Technical analysis completed."),
            ttl_seconds=int(raw_json.get("ttl_seconds", 900)),
        )
