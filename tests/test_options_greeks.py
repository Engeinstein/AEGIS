import pytest
import numpy as np
from aegis.api.routes import parse_barchart_text, import_greeks_data, GreeksImportRequest
from aegis.core.orchestrator import AegisOrchestrator
from aegis.core.strategies.greeks import BarchartGoldGreeks

# Mocked copied Side-by-Side Barchart Options Greeks data
MOCK_BARCHART_DATA = """
Calls	Strike	Puts
Last	Change	Volume	OI	IV	Delta	Gamma	Theta	Vega	Skew		Last	Change	Volume	OI	IV	Delta	Gamma	Theta	Vega	Skew
43.00	+1.20	150	1200	18.50%	+0.52	0.0035	-3.44	1.02	+0.85%	2600.0	12.20	-0.40	80	950	17.80%	-0.48	0.0031	-3.12	1.15	-0.75%
25.00	+0.90	100	900	17.20%	+0.41	0.0028	-2.90	0.82	+0.45%	2650.0	25.50	-0.80	120	1100	18.90%	-0.59	0.0036	-3.80	1.35	-0.90%
"""

def test_barchart_text_parsing():
    parsed = parse_barchart_text(MOCK_BARCHART_DATA)
    
    assert len(parsed) == 4  # 2 rows of CALL + 2 rows of PUT
    
    call_2600 = next(r for r in parsed if r["strike"] == 2600.0 and r["side"] == "CALL")
    assert call_2600["last_price"] == "43.00"
    assert call_2600["iv"] == 18.5
    assert call_2600["delta"] == 0.52
    assert call_2600["gamma"] == 0.0035
    assert call_2600["theta"] == -3.44
    assert call_2600["vega"] == 1.02
    assert call_2600["iv_skew"] == 0.85

    put_2650 = next(r for r in parsed if r["strike"] == 2650.0 and r["side"] == "PUT")
    assert put_2650["last_price"] == "25.50"
    assert put_2650["iv"] == 18.9
    assert put_2650["delta"] == -0.59
    assert put_2650["gamma"] == 0.0036
    assert put_2650["theta"] == -3.80
    assert put_2650["vega"] == 1.35
    assert put_2650["iv_skew"] == -0.90

@pytest.mark.asyncio
async def test_greeks_scoring_and_signals():
    orch = AegisOrchestrator()
    req = GreeksImportRequest(raw_text=MOCK_BARCHART_DATA, atm_iv=18.5)
    
    # Run the import endpoint logic
    res = await import_greeks_data(req, orch)
    
    assert res["status"] == "SUCCESS"
    assert "signals" in res
    assert "atm_iv" in res
    assert res["atm_iv"] == 18.5
    assert "basis_offset" in res
    
    # State has been cached in State Manager
    cached = orch.state_manager.barchart_greeks_signals
    assert cached is not None
    assert cached["atm_iv"] == 18.5
    
    # Evaluate Greeks Strategy using the cached data
    strategy = BarchartGoldGreeks()
    strategy.orch = orch
    
    # Generate mock DataFrame rows for evaluate
    df = [{"close": 2640.0, "rsi": 50.0, "ema_50": 2630.0}]
    eval_res = strategy.evaluate(df, df[0], df[0])
    
    assert eval_res["is_trigger"] in [True, False]
    assert len(eval_res["rules"]) > 0
    assert "ATM Implied Volatility" in "".join(eval_res["rules"])
