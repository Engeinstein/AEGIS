import pytest
from aegis.core.orchestrator import AegisOrchestrator
from aegis.schemas.market import Candle
from datetime import datetime, timedelta


@pytest.mark.asyncio
async def test_full_orchestrator_pipeline():
    orch = AegisOrchestrator()
    symbol = "XAUUSD"

    # Add candles
    for i in range(25):
        c = Candle(
            timestamp=datetime.utcnow() - timedelta(minutes=(25 - i) * 15),
            open=2640.0,
            high=2645.0,
            low=2638.0,
            close=2642.0,
            volume=1000.0,
        )
        orch.state_manager.add_candle(symbol, "M15", c)

    result = await orch.run_cycle(symbol=symbol, current_bid=2645.0, current_ask=2645.3)

    assert result.cycle_id is not None
    assert result.symbol == symbol
    assert result.consensus_net_score != 0.0
    assert len(result.agent_advisories) >= 4
    assert len(orch.cycle_history) == 1
