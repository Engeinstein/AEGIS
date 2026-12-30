import asyncio
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
from datetime import datetime
from aegis.config import settings
from aegis.schemas.market import MarketSnapshot
from aegis.schemas.advisory import AgentAdvisory, StanceEnum
from aegis.llm.client import LLMClient


class BaseSpecialistAgent(ABC):
    """
    Abstract base class for all specialist agents in the AEGIS swarm.
    Guarantees strict schema adherence, isolated timeouts, and fallback to ABSTAIN.
    """

    def __init__(self, agent_id: str, name: str, system_prompt: str, llm_client: Optional[LLMClient] = None):
        self.agent_id = agent_id
        self.name = name
        self.system_prompt = system_prompt
        self.llm = llm_client or LLMClient()

    @abstractmethod
    def build_user_prompt(self, snapshot: MarketSnapshot, cycle_id: str) -> str:
        """Converts MarketSnapshot into compact prompt context for the LLM."""
        pass

    @abstractmethod
    def parse_response_to_advisory(self, raw_json: Dict[str, Any], snapshot: MarketSnapshot, cycle_id: str) -> AgentAdvisory:
        """Validates and maps LLM output to standardized AgentAdvisory."""
        pass

    async def analyze(self, snapshot: MarketSnapshot, cycle_id: str) -> AgentAdvisory:
        """
        Executes parallel analysis with non-blocking timeout.
        If timeout is exceeded or parsing fails, returns an ABSTAIN advisory.
        """
        user_prompt = self.build_user_prompt(snapshot, cycle_id)
        try:
            raw_json = await asyncio.wait_for(
                self.llm.generate_json(
                    system_prompt=self.system_prompt,
                    user_prompt=user_prompt,
                    expected_schema_name=self._get_schema_type(),
                    timeout=settings.agent_timeout_seconds,
                ),
                timeout=settings.agent_timeout_seconds + 0.5,
            )
            return self.parse_response_to_advisory(raw_json, snapshot, cycle_id)
        except asyncio.TimeoutError:
            return AgentAdvisory(
                cycle_id=cycle_id,
                agent_id=self.agent_id,
                symbol=snapshot.symbol,
                stance=StanceEnum.ABSTAIN,
                confidence=0.0,
                reasoning_summary=f"Timeout exceeded ({settings.agent_timeout_seconds}s) - Abstaining.",
                ttl_seconds=300,
            )
        except Exception as e:
            return AgentAdvisory(
                cycle_id=cycle_id,
                agent_id=self.agent_id,
                symbol=snapshot.symbol,
                stance=StanceEnum.ABSTAIN,
                confidence=0.0,
                reasoning_summary=f"Analysis error: {str(e)} - Abstaining.",
                ttl_seconds=300,
            )

    @abstractmethod
    def _get_schema_type(self) -> str:
        pass
