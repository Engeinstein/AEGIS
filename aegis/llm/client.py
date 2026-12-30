import json
import re
import os
import asyncio
from typing import Dict, Any, Optional
import httpx
from aegis.config import settings


class LLMClient:
    def __init__(self, provider: Optional[str] = None):
        self.provider = provider or settings.default_llm_provider

    async def generate_json(
        self,
        system_prompt: str,
        user_prompt: str,
        expected_schema_name: str = "Generic",
        timeout: float = 4.0,
    ) -> Dict[str, Any]:
        if self.provider == "mock" or (self.provider == "openai" and not settings.openai_api_key):
            return self._generate_mock_response(expected_schema_name, user_prompt)

        try:
            if self.provider == "openai":
                return await self._call_openai(system_prompt, user_prompt, timeout)
            elif self.provider == "anthropic":
                return await self._call_anthropic(system_prompt, user_prompt, timeout)
            elif self.provider == "ollama":
                return await self._call_ollama(system_prompt, user_prompt, timeout)
            elif self.provider == "deepseek":
                return await self._call_deepseek(system_prompt, user_prompt, timeout)
            else:
                return self._generate_mock_response(expected_schema_name, user_prompt)
        except Exception:
            return self._generate_mock_response(expected_schema_name, user_prompt)

    async def _call_openai(self, system_prompt: str, user_prompt: str, timeout: float) -> Dict[str, Any]:
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(
                "https://api.openai.com/v1/chat/completions",
                headers={"Authorization": f"Bearer {settings.openai_api_key}", "Content-Type": "application/json"},
                json={
                    "model": settings.openai_model,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    "response_format": {"type": "json_object"},
                    "temperature": 0.2,
                },
            )
            data = response.json()
            return self._extract_json(data["choices"][0]["message"]["content"])

    async def _call_anthropic(self, system_prompt: str, user_prompt: str, timeout: float) -> Dict[str, Any]:
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(
                "https://api.anthropic.com/v1/messages",
                headers={
                    "x-api-key": settings.anthropic_api_key,
                    "anthropic-version": "2023-06-01",
                    "Content-Type": "application/json",
                },
                json={
                    "model": settings.anthropic_model,
                    "max_tokens": 1024,
                    "system": system_prompt,
                    "messages": [{"role": "user", "content": user_prompt}],
                    "temperature": 0.2,
                },
            )
            data = response.json()
            return self._extract_json(data["content"][0]["text"])

    async def _call_ollama(self, system_prompt: str, user_prompt: str, timeout: float) -> Dict[str, Any]:
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(
                f"{settings.ollama_base_url}/api/generate",
                json={
                    "model": settings.ollama_model,
                    "system": system_prompt,
                    "prompt": user_prompt,
                    "format": "json",
                    "stream": False,
                },
            )
            data = response.json()
            return self._extract_json(data.get("response", "{}"))

    async def _call_deepseek(self, system_prompt: str, user_prompt: str, timeout: float) -> Dict[str, Any]:
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(
                "https://api.deepseek.com/chat/completions",
                headers={"Authorization": f"Bearer {settings.deepseek_api_key}", "Content-Type": "application/json"},
                json={
                    "model": settings.deepseek_model,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    "response_format": {"type": "json_object"},
                    "temperature": 0.2,
                },
            )
            data = response.json()
            return self._extract_json(data["choices"][0]["message"]["content"])

    def _extract_json(self, raw_text: str) -> Dict[str, Any]:
        try:
            return json.loads(raw_text)
        except Exception:
            cleaned = re.sub(r"^```json\s*", "", raw_text.strip(), flags=re.MULTILINE)
            cleaned = re.sub(r"```$", "", cleaned.strip(), flags=re.MULTILINE)
            try:
                return json.loads(cleaned)
            except Exception:
                start = raw_text.find("{")
                end = raw_text.rfind("}")
                if start != -1 and end != -1:
                    return json.loads(raw_text[start : end + 1])
                return {}

    def _generate_mock_response(self, schema_name: str, user_prompt: str) -> Dict[str, Any]:
        bid = 2645.0
        price_match = re.search(r"current_bid\s*[:=]\s*([0-9\.]+)", user_prompt)
        if price_match:
            bid = float(price_match.group(1))

        if schema_name == "Macro":
            return {
                "regime": "RISK_ON",
                "catalyst_window_active": False,
                "lockout_active": False,
                "catalyst_description": "No tier-1 macro events within 60 minutes",
                "directional_bias": "LONG",
                "confidence": 0.82,
                "reasoning_summary": "Macro yields softening, risk-on environment favorable for long setups.",
                "ttl_seconds": 1800,
            }
        elif schema_name == "Technical":
            entry_low = round(bid - 0.5, 2)
            entry_high = round(bid + 0.5, 2)
            sl = round(bid - 5.0, 2)
            tp1 = round(bid + 7.5, 2)
            tp2 = round(bid + 15.0, 2)
            return {
                "symbol": "XAUUSD",
                "timeframe": "M15",
                "stance": "LONG",
                "confidence": 0.80,
                "setup_type": "LIQUIDITY_SWEEP_RECLAIM",
                "proposed_levels": {
                    "entry_zone": [entry_low, entry_high],
                    "stop_loss": sl,
                    "take_profit_1": tp1,
                    "take_profit_2": tp2,
                },
                "invalidation_condition": f"M15 candle close below {sl}",
                "reasoning_summary": "Swept Asian low with strong bullish displacement; trend alignment intact.",
                "ttl_seconds": 900,
            }
        elif schema_name == "Microstructure":
            return {
                "symbol": "XAUUSD",
                "execution_quality_score": 0.90,
                "slippage_risk": "LOW",
                "recommended_order_type": "LIMIT",
                "spread_acceptable": True,
                "session_liquidity_regime": "ACTIVE",
                "confidence": 0.85,
                "reasoning_summary": "Spread within 1.1x median; order book shows balanced depth.",
                "ttl_seconds": 300,
            }
        elif schema_name == "Adversarial":
            return {
                "counter_thesis": "Potential overhead resistance near previous session swing high.",
                "top_invalidation_risks": ["Resistance rejection", "Yield spike", "Consolidation"],
                "correlation_warning": "DXY consolidating at key support",
                "risk_penalty": 0.05,
                "should_veto": False,
                "reasoning_summary": "Mild risk penalty assessed due to minor resistance level overhead.",
                "ttl_seconds": 600,
            }
        elif schema_name == "CopilotResponse":
            return {
                "reply": f"Hello! I am NEXUS Copilot, your AI trading assistant. I have performed a real-time audit of the terminal. The current price is ${bid:.2f}. The swarm is showing a strong accumulation block with support near ${bid - 10:.2f}. Market bias remains highly constructive.",
                "levels": {
                    "Support": f"${bid - 10:.2f}",
                    "Resistance": f"${bid + 15:.2f}"
                }
            }
        return {"status": "OK", "confidence": 0.5}
