import pytest
from aegis.api.routes import parse_investing_text, import_dealers_data, DealersImportRequest
from aegis.core.orchestrator import AegisOrchestrator
from aegis.core.strategies.dealers import DealerInventoryMap

# Mocked copied 6-column Investing.com table
MOCK_INVESTING_DATA = """
-0.09	1.96	3534.8	54.10	0.91	22.57%
-0.24	5.65	3560.6	32.09	0.76	22.18%
-0.34	8.74	3572.0	23.70	0.66	21.80%
-0.49	14.51	3586.5	14.90	0.51	21.41%
-0.65	22.66	3600.8	8.89	0.35	21.29%
-0.75	30.16	3611.6	5.61	0.25	21.08%
-0.91	49.75	3634.8	1.96	0.09	20.56%
"""

def test_investing_table_parsing():
    parsed = parse_investing_text(MOCK_INVESTING_DATA)
    
    assert len(parsed) == 7  # 7 strike rows
    
    row_3586 = next(r for r in parsed if r["strike"] == 3586.5)
    assert row_3586["put_delta"] == -0.49
    assert row_3586["put_price"] == 14.51
    assert row_3586["call_price"] == 14.90
    assert row_3586["call_delta"] == 0.51
    assert row_3586["iv"] == 21.41

@pytest.mark.asyncio
async def test_dealer_mapping_state_and_triggers():
    orch = AegisOrchestrator()
    req = DealersImportRequest(raw_text=MOCK_INVESTING_DATA, session="London")
    
    # Import and classify
    res = await import_dealers_data(req, orch)
    
    assert res["status"] == "SUCCESS"
    data = res["data"]
    
    assert data["session"] == "London"
    assert data["main_reclaim_pivot"] == 3586.5
    assert data["active_dealers_support"] == 3572.0
    assert data["dealers_absorption_shelf"] == 3560.6
    assert data["liquidity_absorption_shelf"] == 3534.8
    assert data["immediate_hedge_wall"] == 3600.8
    assert data["upper_inventory_ceiling"] == 3634.8
    
    # Cache state updated
    assert orch.state_manager.investing_greeks_signals["main_reclaim_pivot"] == 3586.5
    
    # Run evaluation inside the dynamic strategy
    strategy = DealerInventoryMap()
    strategy.orch = orch
    
    # Mock spot rates close to Active Support (3572.0)
    df = [{"close": 3573.5, "rsi": 45.0, "ema_50": 3550.0}]
    eval_res = strategy.evaluate(df, df[0], df[0])
    
    assert eval_res["is_trigger"] is True  # Should trigger Buy because price (3573.5) is near Dealers Support (3572.0)
    assert eval_res["direction"] == "buy"
    assert "Dealers Support" in "".join(eval_res["rules"])
