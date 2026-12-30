import pytest
import pandas as pd
import numpy as np
from aegis.core.indicators import InstitutionalIndicatorEngine, IndicatorEngine


def generate_candles(n: int = 70, base_price: float = 2650.0) -> pd.DataFrame:
    np.random.seed(123)
    rows = []
    p = base_price
    for i in range(n):
        o = p
        h = o + np.random.uniform(1.0, 3.5)
        l = o - np.random.uniform(1.0, 3.5)
        c = l + np.random.uniform(0.5, (h - l))
        p = c
        rows.append({"open": o, "high": h, "low": l, "close": c, "volume": 120.0 + (i * 1.5)})
    return pd.DataFrame(rows)


def test_trend_and_equilibrium():
    engine = InstitutionalIndicatorEngine()
    df = generate_candles(60)
    atr = 2.5
    res = engine.compute_trend_equilibrium(df, atr)

    # Multi-EMA Ribbon
    rb = res["ribbon"]
    assert "ema_9" in rb
    assert "ema_20" in rb
    assert "ema_50" in rb
    assert "ema_200" in rb
    assert "slope_deg" in rb
    assert "spread_distance" in rb
    assert "state" in rb

    # VWAP & Bands
    vw = res["vwap"]
    assert "daily_vwap" in vw
    assert "bands" in vw
    assert "plus_1sigma" in vw["bands"]
    assert "minus_1sigma" in vw["bands"]
    assert "plus_2sigma" in vw["bands"]
    assert "plus_3sigma" in vw["bands"]

    # Ichimoku Equilibrium
    ichi = res["ichimoku"]
    assert "kijun_equilibrium" in ichi
    assert "cloud_twist" in ichi


def test_momentum_and_order_flow():
    engine = InstitutionalIndicatorEngine()
    df = generate_candles(60)
    res = engine.compute_momentum_order_flow(df)

    # RSI & Divergence
    assert "rsi" in res
    assert 0 <= res["rsi"]["value"] <= 100
    assert "divergence" in res["rsi"]

    # MACD & Velocity
    assert "macd" in res
    assert "line" in res["macd"]
    assert "signal" in res["macd"]
    assert "histogram" in res["macd"]
    assert "velocity" in res["macd"]

    # CVD & Absorption
    assert "cvd" in res
    assert "cumulative_delta" in res["cvd"]
    assert "trend" in res["cvd"]
    assert "absorption_detected" in res["cvd"]

    # Stoch RSI & MFI
    assert "stoch_rsi" in res
    assert "mfi_14" in res


def test_volatility_and_regimes():
    engine = InstitutionalIndicatorEngine()
    df = generate_candles(60)
    atr = 2.5
    price = 2650.0
    res = engine.compute_volatility_regimes(df, atr, price)

    # ATR & Normalized ATR %
    assert "atr" in res
    assert res["atr"]["raw_14"] == 2.5
    assert "%" in res["atr"]["natr_pct"]
    assert "atr_ratio_50" in res["atr"]

    # ADX & Directional Indicators
    assert "adx" in res
    assert "value" in res["adx"]
    assert "plus_di" in res["adx"]
    assert "minus_di" in res["adx"]

    # TTM Volatility Squeeze
    assert "ttm_squeeze" in res
    assert "status" in res["ttm_squeeze"]
    assert "is_active" in res["ttm_squeeze"]

    # Choppiness Index (CHOP 14)
    assert "choppiness" in res
    assert 0 <= res["choppiness"]["index"] <= 100
    assert "regime" in res["choppiness"]


def test_indicator_full_analyze_and_compatibility():
    engine = InstitutionalIndicatorEngine()
    df = generate_candles(60)
    res = engine.analyze(df)

    assert "trend_equilibrium" in res
    assert "momentum_order_flow" in res
    assert "volatility_regimes" in res

    # Backwards compatibility
    compat_res = IndicatorEngine().compute(df)
    assert "ema" in compat_res
    assert "rsi" in compat_res
    assert "macd" in compat_res
    assert "bb" in compat_res
    assert "atr" in compat_res
