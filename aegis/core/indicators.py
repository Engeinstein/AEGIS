import numpy as np
import pandas as pd
from typing import Dict, Any, List, Optional, Tuple


class InstitutionalIndicatorEngine:
    """
    Institutional Multi-Dimensional Quantitative Indicator Engine.
    Organized into 3 functional dimensions:
    1. Trend & Dynamic Equilibrium (Where is value?)
    2. Momentum & Order Flow Proxies (How strong is the push?)
    3. Volatility & Regime Classifiers (How much breathing room is needed?)
    """

    def __init__(self, rsi_period: int = 14, atr_period: int = 14):
        self.rsi_period = rsi_period
        self.atr_period = atr_period

    def calculate_atr(self, df: pd.DataFrame, period: int = 14) -> pd.Series:
        high = df['high']
        low = df['low']
        close = df['close']
        tr1 = high - low
        tr2 = (high - close.shift(1)).abs()
        tr3 = (low - close.shift(1)).abs()
        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        return tr.rolling(window=period).mean()

    def compute_trend_equilibrium(self, df: pd.DataFrame, atr: float) -> Dict[str, Any]:
        """Dimension 1: Trend & Dynamic Equilibrium - Multi-EMA Ribbon & Ichimoku."""
        close, high, low = df['close'], df['high'], df['low']
        e9 = close.ewm(span=9, adjust=False).mean()
        e20 = close.ewm(span=20, adjust=False).mean()
        e50 = close.ewm(span=50, adjust=False).mean()
        e200 = close.ewm(span=200, adjust=False).mean() if len(close) >= 200 else e50
        s10 = close.rolling(10).mean()
        s100 = close.rolling(100).mean() if len(close) >= 100 else close.rolling(min(len(close), 20)).mean()
        t9 = (high.rolling(9).max() + low.rolling(9).min()) / 2.0
        k26 = (high.rolling(26).max() + low.rolling(26).min()) / 2.0
        sa = (t9 + k26) / 2.0
        sb = (high.rolling(52).max() + low.rolling(52).min()) / 2.0 if len(high) >= 52 else k26
        return {
            "ema_9": round(e9.iloc[-1], 2), "ema_20": round(e20.iloc[-1], 2), "ema_50": round(e50.iloc[-1], 2), "ema_200": round(e200.iloc[-1], 2),
            "sma_10": round(s10.iloc[-1], 2), "sma_100": round(s100.iloc[-1], 2),
            "ichimoku": {"tenkan": round(t9.iloc[-1], 2), "kijun": round(k26.iloc[-1], 2), "span_a": round(sa.iloc[-1], 2), "span_b": round(sb.iloc[-1], 2)}
        }

    def compute_card_2(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Dimension 2: Trend Stops & Pivots - Parabolic SAR & Daily Pivot Points."""
        high, low, close = df['high'], df['low'], df['close']
        af, max_af = 0.02, 0.2
        psar = close.values.copy()
        bull = True; af_curr = af; ep = high.values[0]; psar[0] = low.values[0]
        for i in range(1, len(close)):
            psar[i] = psar[i-1] + af_curr * (ep - psar[i-1])
            if bull:
                if low.values[i] < psar[i]: bull = False; psar[i] = ep; ep = low.values[i]; af_curr = af
                else:
                    if high.values[i] > ep: ep = high.values[i]; af_curr = min(af_curr + af, max_af)
                    if low.values[i-1] < psar[i]: psar[i] = low.values[i-1]
                    if i > 1 and low.values[i-2] < psar[i]: psar[i] = low.values[i-2]
            else:
                if high.values[i] > psar[i]: bull = True; psar[i] = ep; ep = high.values[i]; af_curr = af
                else:
                    if low.values[i] < ep: ep = low.values[i]; af_curr = min(af_curr + af, max_af)
                    if high.values[i-1] > psar[i]: psar[i] = high.values[i-1]
                    if i > 1 and high.values[i-2] > psar[i]: psar[i] = high.values[i-2]
        h, l, c = float(high.max()), float(low.min()), float(close.iloc[-1])
        pp = (h + l + c) / 3.0
        return {
            "psar": {"value": round(psar[-1], 2), "state": "BULLISH" if close.iloc[-1] > psar[-1] else "BEARISH"},
            "pivots": {"pp": round(pp, 2), "r1": round(2*pp-l, 2), "s1": round(2*pp-h, 2), "r2": round(pp+h-l, 2), "s2": round(pp-(h-l), 2)}
        }
    def compute_card_3(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Dimension 3: Momentum & Oscillators - RSI, MACD, Stoch RSI."""
        close = df['close']
        delta = close.diff(); gain = delta.clip(lower=0); loss = -delta.clip(upper=0)
        avg_g = gain.ewm(com=13, adjust=False).mean(); avg_l = loss.ewm(com=13, adjust=False).mean()
        rsi = 100 - (100 / (1 + avg_g / (avg_l + 1e-9)))
        e12 = close.ewm(span=12, adjust=False).mean(); e26 = close.ewm(span=26, adjust=False).mean()
        macd = e12 - e26; sig = macd.ewm(span=9, adjust=False).mean(); hist = macd - sig
        min_r = rsi.rolling(14).min(); max_r = rsi.rolling(14).max()
        sk = 100 * (rsi - min_r) / (max_r - min_r + 1e-9); sd = sk.rolling(3).mean()
        return {
            "rsi_14": round(rsi.iloc[-1], 2),
            "macd": {"line": round(macd.iloc[-1], 3), "signal": round(sig.iloc[-1], 3), "hist": round(hist.iloc[-1], 3)},
            "stoch_rsi": {"k": round(sk.iloc[-1], 1), "d": round(sd.iloc[-1], 1)}
        }

    def compute_card_4(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Dimension 4: Cyclical & Range Oscillators - CCI, Williams %R, MFI."""
        high, low, close, vol = df['high'], df['low'], df['close'], df.get('volume', pd.Series(1, index=df.index))
        tp = (high + low + close) / 3.0; tp_sma = tp.rolling(20).mean(); tp_mad = tp.rolling(20).apply(lambda x: np.abs(x - x.mean()).mean(), raw=True)
        cci = (tp - tp_sma) / (0.015 * tp_mad + 1e-9)
        wpr = -100 * (high.rolling(14).max() - close) / (high.rolling(14).max() - low.rolling(14).min() + 1e-9)
        mf = tp * vol; pos = pd.Series(np.where(tp > tp.shift(1), mf, 0), index=df.index).rolling(14).sum()
        neg = pd.Series(np.where(tp < tp.shift(1), mf, 0), index=df.index).rolling(14).sum()
        mfi = 100 - (100 / (1 + pos / (neg + 1e-9)))
        return {
            "cci_20": {"value": round(cci.iloc[-1], 1), "state": "OVERBOUGHT" if cci.iloc[-1] > 100 else ("OVERSOLD" if cci.iloc[-1] < -100 else "NEUTRAL")},
            "williams_r": {"value": round(wpr.iloc[-1], 1), "state": "OVERBOUGHT" if wpr.iloc[-1] > -20 else ("OVERSOLD" if wpr.iloc[-1] < -80 else "NEUTRAL")},
            "mfi_14": round(mfi.iloc[-1], 1)
        }
    def compute_card_5(self, df: pd.DataFrame, atr: float) -> Dict[str, Any]:
        """Dimension 5: Volume & Order Flow - VWAP, CVD, CMF, RVol."""
        close, high, low, vol = df['close'], df['high'], df['low'], df.get('volume', pd.Series(1, index=df.index))
        tp = (high + low + close) / 3.0; cpv = (tp * vol).cumsum(); cv = vol.cumsum() + 1e-9; vwap = cpv / cv
        vstd = max(atr * 0.5, float(np.sqrt((((tp - vwap)**2) * vol).cumsum() / cv).iloc[-1]))
        cvd = (((close - low) - (high - close)) / (high - low + 1e-9) * vol).cumsum()
        cmf = (((close - low) - (high - close)) / (high - low + 1e-9) * vol).rolling(20).sum() / (vol.rolling(20).sum() + 1e-9)
        v20 = vol.rolling(20).mean().iloc[-1]
        return {
            "vwap": {"value": round(vwap.iloc[-1], 2), "p1": round(vwap.iloc[-1]+vstd, 2), "m1": round(vwap.iloc[-1]-vstd, 2), "p2": round(vwap.iloc[-1]+2*vstd, 2), "m2": round(vwap.iloc[-1]-2*vstd, 2)},
            "cvd": round(cvd.iloc[-1], 1), "cmf_20": {"value": round(cmf.iloc[-1], 3), "state": "ACCUMULATION" if cmf.iloc[-1] > 0 else "DISTRIBUTION"}, "rvol": round(float(vol.iloc[-1]) / (v20 + 1e-9), 2)
        }

        # 3. Cumulative Volume Delta (CVD) & Absorption
        clv = ((close - low) - (high - close)) / ((high - low) + 1e-9)
        vol_delta = clv * vol
        cvd_series = vol_delta.cumsum()
        curr_cvd = float(cvd_series.iloc[-1])
        cvd_10_ago = float(cvd_series.iloc[-10]) if len(cvd_series) >= 10 else curr_cvd
        delta_10b = curr_cvd - cvd_10_ago

        if curr_cvd >= 0:
            cvd_trend = "NET BUY ACCUMULATION" if delta_10b >= 0 else "NET BUY BIAS (SHORT-TERM OUTFLOW)"
        else:
            cvd_trend = "NET SELL DISTRIBUTION" if delta_10b <= 0 else "NET SELL BIAS (INTRADAY REBOUND)"

        p_10_high = float(high.iloc[-10:].max())
        curr_h = float(high.iloc[-1])
        is_absorption = (curr_h >= p_10_high and delta_10b < 0)
        cvd_status = "PASSIVE ABSORPTION (SELLER OVERHANG)" if is_absorption else "BALANCED TWO-WAY FLOW"

        # 4. Stochastic RSI & Money Flow Index (MFI 14)
        min_rsi = rsi_series.rolling(14).min()
        max_rsi = rsi_series.rolling(14).max()
        stoch_rsi_k = 100.0 * ((rsi_series - min_rsi) / (max_rsi - min_rsi + 1e-9))
        stoch_rsi_d = stoch_rsi_k.rolling(3).mean()

        # Money Flow Index (MFI 14)
        typical_p = (high + low + close) / 3.0
        money_flow = typical_p * vol
        pos_flow = pd.Series(np.where(typical_p > typical_p.shift(1), money_flow, 0.0), index=df.index).rolling(14).sum()
        neg_flow = pd.Series(np.where(typical_p < typical_p.shift(1), money_flow, 0.0), index=df.index).rolling(14).sum()
        mfi_ratio = pos_flow / (neg_flow + 1e-9)
        mfi_14 = 100.0 - (100.0 / (1.0 + mfi_ratio))

        if curr_rsi >= 70:
            rsi_zone = "OVERBOUGHT (>= 70)"
        elif curr_rsi <= 30:
            rsi_zone = "OVERSOLD (<= 30)"
        elif 45 <= curr_rsi <= 55:
            rsi_zone = "NEUTRAL CONSOLIDATION (45-55)"
        elif curr_rsi > 55:
            rsi_zone = "BULLISH BIAS (55-70)"
        else:
            rsi_zone = "BEARISH BIAS (30-45)"

        return {
            "rsi": {
                "value": round(curr_rsi, 2),
                "zone": rsi_zone,
                "divergence": div_flag,
            },
            "macd": {
                "line": round(float(macd_line.iloc[-1]), 3),
                "signal": round(float(signal_line.iloc[-1]), 3),
                "histogram": round(curr_hist, 3),
                "velocity": velocity,
                "pace_detail": pace_detail,
            },
            "cvd": {
                "cumulative_delta": round(curr_cvd, 1),
                "trend": cvd_trend,
                "delta_10b": round(delta_10b, 1),
                "absorption_detected": is_absorption,
                "status": cvd_status,
            },
            "stoch_rsi": {
                "k": round(float(stoch_rsi_k.iloc[-1]), 1) if not pd.isna(stoch_rsi_k.iloc[-1]) else 50.0,
                "d": round(float(stoch_rsi_d.iloc[-1]), 1) if not pd.isna(stoch_rsi_d.iloc[-1]) else 50.0,
            },
            "mfi_14": round(float(mfi_14.iloc[-1]), 1) if not pd.isna(mfi_14.iloc[-1]) else 50.0,
        }

    def compute_card_6(self, df: pd.DataFrame, atr: float) -> Dict[str, Any]:
        """Dimension 6: Volatility & Channels - ATR, ADX, BB, KC, DC, CHOP."""
        close, high, low = df['close'], df['high'], df['low']
        tr = np.maximum(high - low, np.maximum((high - close.shift(1)).abs(), (low - close.shift(1)).abs()))
        up, dn = high.diff(), -low.diff()
        pdm = np.where((up > dn) & (up > 0), up, 0); ndm = np.where((dn > up) & (dn > 0), dn, 0)
        tr14 = tr.rolling(14).mean() + 1e-9; pdi = 100 * pd.Series(pdm, index=df.index).rolling(14).mean() / tr14; ndi = 100 * pd.Series(ndm, index=df.index).rolling(14).mean() / tr14
        adx = (100 * (pdi - ndi).abs() / (pdi + ndi + 1e-9)).rolling(14).mean()
        s20 = close.rolling(20).mean(); std20 = close.rolling(20).std(); bb_u = s20 + 2*std20; bb_l = s20 - 2*std20
        e20 = close.ewm(span=20, adjust=False).mean(); kc_u = e20 + 1.5*atr; kc_l = e20 - 1.5*atr
        dc_u = high.rolling(20).max(); dc_l = low.rolling(20).min(); dc_m = (dc_u + dc_l) / 2
        chop = 100 * np.log10(tr.rolling(14).sum() / (high.rolling(14).max() - low.rolling(14).min() + 1e-9)) / np.log10(14.0)
        return {
            "atr": round(atr, 2), "natr": round((atr / (close.iloc[-1] + 1e-9)) * 100, 2),
            "adx": {"val": round(adx.iloc[-1], 1), "pdi": round(pdi.iloc[-1], 1), "ndi": round(ndi.iloc[-1], 1)},
            "bb": {"upper": round(bb_u.iloc[-1], 2), "lower": round(bb_l.iloc[-1], 2)},
            "kc": {"upper": round(kc_u.iloc[-1], 2), "lower": round(kc_l.iloc[-1], 2)},
            "dc": {"upper": round(dc_u.iloc[-1], 2), "mid": round(dc_m.iloc[-1], 2), "lower": round(dc_l.iloc[-1], 2)},
            "chop": round(float(chop.iloc[-1]), 1)
        }
    def analyze(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Runs the complete 6-card institutional indicator analysis."""
        if len(df) < 20: return {"error": "Insufficient data"}
        current_price = float(df['close'].iloc[-1])
        atr = float(self.calculate_atr(df, self.atr_period).iloc[-1])
        return {
            "price": round(current_price, 2),
            "card_1": self.compute_card_1(df, atr),
            "card_2": self.compute_card_2(df),
            "card_3": self.compute_card_3(df),
            "card_4": self.compute_card_4(df),
            "card_5": self.compute_card_5(df, atr),
            "card_6": self.compute_card_6(df, atr),
            "ema": {"fast": round(df['close'].ewm(span=20).mean().iloc[-1], 2), "slow": round(df['close'].ewm(span=50).mean().iloc[-1], 2), "slope": "0°", "cross": "None"},
            "rsi": {"value": 0, "zone": "None", "divergence": "None"},
            "macd": {"line": 0, "signal": 0, "histogram": 0},
            "bb": {"upper": 0, "middle": 0, "lower": 0}, "atr": atr
        }

    def compute(self, data: pd.DataFrame) -> Dict[str, Any]:
        return self.analyze(data)

IndicatorEngine = InstitutionalIndicatorEngine



