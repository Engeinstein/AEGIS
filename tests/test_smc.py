import pytest
import pandas as pd
import numpy as np
from aegis.core.smc import SMCEngine


def generate_synthetic_candles(n: int = 80, base_price: float = 2640.0) -> pd.DataFrame:
    np.random.seed(42)
    rows = []
    p = base_price
    for i in range(n):
        o = p
        # Add some wave structure to create clear fractals
        cycle = np.sin(i / 5.0) * 4.0
        h = o + 2.0 + max(0.0, cycle)
        l = o - 2.0 + min(0.0, cycle)
        c = (h + l) / 2.0
        p = c
        rows.append({"open": o, "high": h, "low": l, "close": c, "volume": 100.0 + (i * 2)})
    return pd.DataFrame(rows)


def test_smc_fractal_swings():
    engine = SMCEngine()
    df = generate_synthetic_candles(60)
    highs, lows = engine.find_fractal_swings(df, window=3)
    assert len(highs) > 0
    assert len(lows) > 0
    for h in highs:
        assert h["type"] == "SWING_HIGH"
        assert h["price"] > 0
    for l in lows:
        assert l["type"] == "SWING_LOW"
        assert l["price"] > 0


def test_smc_dealing_range_and_ote():
    engine = SMCEngine()
    swing_highs = [{"price": 2700.0, "type": "SWING_HIGH"}]
    swing_lows = [{"price": 2600.0, "type": "SWING_LOW"}]

    # Price at 2650 -> exactly 50% equilibrium
    res_eq = engine.compute_dealing_range(2650.0, swing_highs, swing_lows)
    assert res_eq["equilibrium_50"] == 2650.0
    assert res_eq["location_pct"] == 50.0

    # Price at 2680 -> in Premium (>50%)
    res_prem = engine.compute_dealing_range(2680.0, swing_highs, swing_lows)
    assert res_prem["location_pct"] == 80.0
    assert "PREMIUM" in res_prem["regime"]

    # Price at 2620 -> in Discount (<50%)
    res_disc = engine.compute_dealing_range(2620.0, swing_highs, swing_lows)
    assert res_disc["location_pct"] == 20.0
    assert "DISCOUNT" in res_disc["regime"]

    # Check OTE levels
    ote = res_eq["ote"]
    assert ote["fib_618"] == round(2700.0 - (100.0 * 0.618), 2)
    assert ote["fib_705"] == round(2700.0 - (100.0 * 0.705), 2)
    assert ote["fib_790"] == round(2700.0 - (100.0 * 0.790), 2)


def test_smc_structure_breaks():
    engine = SMCEngine()
    # Create clean bullish BOS scenario
    rows = []
    for i in range(30):
        rows.append({"open": 2640.0 + i, "high": 2642.0 + i, "low": 2639.0 + i, "close": 2641.5 + i, "volume": 100})
    df = pd.DataFrame(rows)
    swing_highs = [{"price": 2650.0, "type": "SWING_HIGH"}]
    swing_lows = [{"price": 2635.0, "type": "SWING_LOW"}]

    res = engine.detect_structure_breaks(df, swing_highs, swing_lows)
    assert res["active_trend"] == "BULLISH"
    assert res["protected_low"] > 0
    assert res["invalidation_level"] > 0


def test_smc_fvgs_and_order_blocks():
    engine = SMCEngine()
    # Create deliberate bullish FVG pattern:
    # Candle 0: High = 2640.0
    # Candle 1: Big impulsive green candle
    # Candle 2: Low = 2645.0 -> Gap between 2640.0 and 2645.0
    df = pd.DataFrame([
        {"open": 2635.0, "high": 2640.0, "low": 2634.0, "close": 2638.0, "volume": 100},
        {"open": 2638.0, "high": 2652.0, "low": 2638.0, "close": 2650.0, "volume": 500},
        {"open": 2650.0, "high": 2658.0, "low": 2645.0, "close": 2655.0, "volume": 200},
        {"open": 2655.0, "high": 2660.0, "low": 2652.0, "close": 2658.0, "volume": 150},
    ])
    fvgs, bprs, hist_f = engine.detect_fvgs_and_bprs(df, current_price=2658.0)
    assert len(fvgs) > 0
    fvg = fvgs[0]
    assert fvg["type"] == "BULLISH_FVG"
    assert fvg["bottom"] == 2640.0
    assert fvg["top"] == 2645.0
    assert fvg["consequent_encroachment"] == 2642.5  # Exact 50% CE


def test_smc_full_analysis():
    engine = SMCEngine()
    df_m15 = generate_synthetic_candles(70)
    df_m5 = generate_synthetic_candles(70)
    df_h4 = generate_synthetic_candles(50)
    df_d1 = generate_synthetic_candles(30)

    res = engine.analyze(df_m15, df_m5=df_m5, df_h4=df_h4, df_d1=df_d1)
    assert "multi_tf_matrix" in res
    assert "dealing_range" in res
    assert "structure" in res
    assert "liquidity" in res
    assert "order_blocks" in res
    assert "fvgs" in res
    assert "internal_structure" in res
    assert "confluence_score" in res["multi_tf_matrix"]
