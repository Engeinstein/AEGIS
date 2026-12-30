import numpy as np
import pandas as pd
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, time, timedelta
import pytz

class SMCEngine:
    """Institutional 12-Block Smart Money Concepts Terminal Engine (Upgraded)."""

    def __init__(self, atr_period: int = 14):
        self.atr_period = atr_period
        self.confirmed_trend = "BULLISH"

    def _safe_round(self, val, digits=2):
        try:
            if val is None: return None
            f_val = float(val)
            if np.isnan(f_val) or np.isinf(f_val): return None
            return round(f_val, digits)
        except: return None

    def _sanitize(self, obj):
        if isinstance(obj, dict):
            return {k: self._sanitize(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [self._sanitize(v) for v in obj]
        elif isinstance(obj, float):
            if np.isnan(obj) or np.isinf(obj): return None
        return obj

    def calculate_atr(self, df: pd.DataFrame, period: int = 14) -> pd.Series:
        if df.empty or len(df) < 2: return pd.Series()
        high, low, close = df["high"], df["low"], df["close"]
        tr = pd.concat([high - low, (high - close.shift(1)).abs(), (low - close.shift(1)).abs()], axis=1).max(axis=1)
        return tr.rolling(window=period).mean()

    def find_swings(self, df: pd.DataFrame, window: int = 5) -> Tuple[List[Dict], List[Dict]]:
        highs, lows = [], []
        if df.empty or len(df) < window * 2: return highs, lows
        for i in range(window, len(df) - window):
            curr_h, curr_l = df["high"].iloc[i], df["low"].iloc[i]
            if all(df["high"].iloc[i-k] < curr_h for k in range(1, window+1)) and \
               all(df["high"].iloc[i+k] <= curr_h for k in range(1, window+1)):
                highs.append({"price": float(curr_h), "index": i, "time": df["time"].iloc[i] if "time" in df.columns else i})
            if all(df["low"].iloc[i-k] > curr_l for k in range(1, window+1)) and \
               all(df["low"].iloc[i+k] >= curr_l for k in range(1, window+1)):
                lows.append({"price": float(curr_l), "index": i, "time": df["time"].iloc[i] if "time" in df.columns else i})
        return highs, lows

    def get_structure(self, df: pd.DataFrame) -> Dict[str, Any]:
        if df.empty: return {"trend": "AWAITING DATA", "last_break": "-", "protected_low": None, "protected_high": None, "weak_high": None, "weak_low": None, "age": 0}
        highs, lows = self.find_swings(df)
        curr_c = df["close"].iloc[-1]
        if not highs or not lows:
            return {"trend": "NEUTRAL", "last_break": "NONE", "protected_low": None, "protected_high": None, "weak_high": None, "weak_low": None, "age": 0}
        last_sh, last_sl = highs[-1]["price"], lows[-1]["price"]
        trend = "BULLISH"
        last_break = "NONE"
        if curr_c > last_sh:
            last_break = "BULLISH BOS"
            trend = "BULLISH"
        elif curr_c < last_sl:
            last_break = "BEARISH CHOCH"
            trend = "BEARISH"
        else:
            if last_sh > (highs[-2]["price"] if len(highs)>1 else 0): trend = "BULLISH"
            else: trend = "BEARISH"
        return {
            "trend": trend,
            "last_break": last_break,
            "protected_low": self._safe_round(min([l["price"] for l in lows[-3:]])),
            "protected_high": self._safe_round(max([h["price"] for h in highs[-3:]])),
            "weak_high": self._safe_round(max([h["price"] for h in highs[-3:]])),
            "weak_low": self._safe_round(min([l["price"] for l in lows[-3:]])),
            "age": int(len(df) - max(highs[-1]["index"], lows[-1]["index"]))
        }

    def compute_pd_arrays(self, df: pd.DataFrame) -> Dict[str, List[Dict]]:
        if df.empty or len(df) < 5: return {"fvgs": [], "ifvgs": [], "bprs": [], "obs": [], "mitigation": [], "propulsion": []}
        fvgs, ifvgs, bprs, obs, mitigation, propulsion = [], [], [], [], [], []
        for i in range(2, len(df)):
            if df["low"].iloc[i] > df["high"].iloc[i-2]:
                fvg = {"type": "BULL FVG", "top": df["low"].iloc[i], "bot": df["high"].iloc[i-2], "ce": (df["low"].iloc[i] + df["high"].iloc[i-2])/2, "age": len(df)-i}
                min_after = df["low"].iloc[i+1:].min() if i < len(df)-1 else fvg["top"]
                fvg["fill_pct"] = min(100, max(0, (fvg["top"] - min_after) / (fvg["top"] - fvg["bot"]) * 100)) if fvg["top"] > fvg["bot"] else 100
                if fvg["fill_pct"] < 100: fvgs.append(fvg)
            if df["high"].iloc[i] < df["low"].iloc[i-2]:
                fvg = {"type": "BEAR FVG", "top": df["low"].iloc[i-2], "bot": df["high"].iloc[i], "ce": (df["low"].iloc[i-2] + df["high"].iloc[i])/2, "age": len(df)-i}
                max_after = df["high"].iloc[i+1:].max() if i < len(df)-1 else fvg["bot"]
                fvg["fill_pct"] = min(100, max(0, (max_after - fvg["bot"]) / (fvg["top"] - fvg["bot"]) * 100)) if fvg["top"] > fvg["bot"] else 100
                if fvg["fill_pct"] < 100: fvgs.append(fvg)
        for i in range(1, len(df)-1):
            if df["close"].iloc[i] < df["open"].iloc[i] and df["close"].iloc[i+1] > df["high"].iloc[i]:
                ob = {"type": "BULL OB", "top": df["high"].iloc[i], "bot": df["low"].iloc[i], "mt": (df["high"].iloc[i]+df["low"].iloc[i])/2, "age": len(df)-i}
                if (df["low"].iloc[i+1:] > ob["bot"]).all():
                     if obs and ob["bot"] > obs[-1]["bot"] and ob["top"] < obs[-1]["top"]:
                         ob["type"] = "BULL PROPULSION"
                         propulsion.append(ob)
                     else: obs.append(ob)
            if df["close"].iloc[i] > df["open"].iloc[i] and df["close"].iloc[i+1] < df["low"].iloc[i]:
                ob = {"type": "BEAR OB", "top": df["high"].iloc[i], "bot": df["low"].iloc[i], "mt": (df["high"].iloc[i]+df["low"].iloc[i])/2, "age": len(df)-i}
                if (df["high"].iloc[i+1:] < ob["top"]).all():
                     if obs and ob["top"] < obs[-1]["top"] and ob["bot"] > obs[-1]["bot"]:
                         ob["type"] = "BEAR PROPULSION"
                         propulsion.append(ob)
                     else: obs.append(ob)
        return {"fvgs": fvgs[-5:], "ifvgs": ifvgs[-3:], "bprs": bprs[-3:], "obs": obs[-5:], "mitigation": mitigation[-3:], "propulsion": propulsion[-3:]}

    def generate_setups(self, matrix: Dict[str, Any]) -> List[Dict[str, Any]]:
        setups = []
        m15_trend = matrix["card_1"]["m15"]["trend"]
        if m15_trend == "BULLISH":
            buy_zone = None
            confluences = ["HTF BULLISH"]
            if matrix["card_7"]["obs"]:
                buy_zone = matrix["card_7"]["obs"][-1]
                confluences.append("UNMITIGATED OB")
            elif matrix["card_9"]["fvgs"]:
                buy_zone = matrix["card_9"]["fvgs"][-1]
                confluences.append("FVG GAP")
            if buy_zone:
                setups.append({"direction": "LONG", "model": "SMC Trend Continuation", "entry": f"{self._safe_round(buy_zone['bot'])} - {self._safe_round(buy_zone['top'])}", "sl": self._safe_round(buy_zone['bot'] - 2.0), "tp1": matrix["card_4"]["bsl"], "rr": "1:3.2", "confluence": ", ".join(confluences)})
        elif m15_trend == "BEARISH":
            sell_zone = None
            confluences = ["HTF BEARISH"]
            if matrix["card_7"]["obs"]:
                bear_obs = [o for o in matrix["card_7"]["obs"] if "BEAR" in o["type"]]
                if bear_obs:
                    sell_zone = bear_obs[-1]
                    confluences.append("UNMITIGATED OB")
            if sell_zone:
                setups.append({"direction": "SHORT", "model": "SMC Trend Continuation", "entry": f"{self._safe_round(sell_zone['bot'])} - {self._safe_round(sell_zone['top'])}", "sl": self._safe_round(sell_zone['top'] + 2.0), "tp1": matrix["card_4"]["ssl"], "rr": "1:2.8", "confluence": ", ".join(confluences)})
        return setups if setups else [{"direction": "WAIT", "model": "NO VALID SETUP", "entry": "-", "sl": "-", "tp1": "-", "rr": "-", "confluence": "AWAITING CONFLUENCE"}]

    def analyze_matrix(self, symbol: str, df_m5: pd.DataFrame, df_m15: pd.DataFrame, df_h1: pd.DataFrame, df_h4: pd.DataFrame, df_d1: pd.DataFrame) -> Dict[str, Any]:
        try:
            tz_ny = pytz.timezone("America/New_York")
            now_ny = datetime.now(tz_ny)
            s_m5, s_m15, s_h1, s_h4, s_d1 = self.get_structure(df_m5), self.get_structure(df_m15), self.get_structure(df_h1), self.get_structure(df_h4), self.get_structure(df_d1)
            curr_p = self._safe_round(df_m15["close"].iloc[-1] if not df_m15.empty else None)
            s_m15["price"] = curr_p
            c2 = {"last_break": s_m15.get("last_break", "-"), "age": s_m15.get("age", 0), "protected": s_m15.get("protected_low") if s_m15.get("trend") == "BULLISH" else s_m15.get("protected_high"), "target": s_m15.get("weak_high") if s_m15.get("trend") == "BULLISH" else s_m15.get("weak_low"), "status": "VALID" if s_m15.get("last_break") != "NONE" else "NEUTRAL"}
            highs_m15, lows_m15 = self.find_swings(df_m15)
            sw_h = self._safe_round(highs_m15[-1]["price"] if highs_m15 else df_m15["high"].max() if not df_m15.empty else None)
            sw_l = self._safe_round(lows_m15[-1]["price"] if lows_m15 else df_m15["low"].min() if not df_m15.empty else None)
            rng = (sw_h - sw_l) if (sw_h is not None and sw_l is not None) else 0
            c3 = {"high": sw_h, "low": sw_l, "eq": self._safe_round(sw_l + 0.5 * rng) if sw_l is not None else None, "ote_618": self._safe_round(sw_h - 0.618 * rng if s_m15.get("trend") == "BULLISH" else sw_l + 0.618 * rng) if sw_h is not None and sw_l is not None else None, "ote_705": self._safe_round(sw_h - 0.705 * rng if s_m15.get("trend") == "BULLISH" else sw_l + 0.705 * rng) if sw_h is not None and sw_l is not None else None, "ote_790": self._safe_round(sw_h - 0.790 * rng if s_m15.get("trend") == "BULLISH" else sw_l + 0.790 * rng) if sw_h is not None and sw_l is not None else None, "pct": self._safe_round(((curr_p - sw_l) / rng) * 100, 1) if (rng and rng != 0 and curr_p is not None and sw_l is not None) else None}
            bsl = self._safe_round(max([h["price"] for h in highs_m15[-5:]])) if highs_m15 else sw_h
            ssl = self._safe_round(min([l["price"] for l in lows_m15[-5:]])) if lows_m15 else sw_l
            c4 = {"bsl": bsl, "ssl": ssl, "bsl_dist": self._safe_round(abs(bsl - curr_p), 1) if (bsl is not None and curr_p is not None) else None, "ssl_dist": self._safe_round(abs(ssl - curr_p), 1) if (ssl is not None and curr_p is not None) else None, "bsl_status": "SWEPT" if (not df_m15.empty and bsl is not None and df_m15["high"].iloc[-1] >= bsl) else "FRESH", "ssl_status": "SWEPT" if (not df_m15.empty and ssl is not None and df_m15["low"].iloc[-1] <= ssl) else "FRESH"}
            atr_ser = self.calculate_atr(df_m15)
            atr = atr_ser.iloc[-1] if not atr_ser.empty else 0
            eqh_price, eqh_count = None, 0
            for i in range(len(highs_m15)-1):
                if abs(highs_m15[i]["price"] - highs_m15[i+1]["price"]) < (atr * 0.15 if atr else 0.5):
                    eqh_price, eqh_count = (highs_m15[i]["price"] + highs_m15[i+1]["price"]) / 2, 2
            eql_price, eql_count = None, 0
            for i in range(len(lows_m15)-1):
                if abs(lows_m15[i]["price"] - lows_m15[i+1]["price"]) < (atr * 0.15 if atr else 0.5):
                    eql_price, eql_count = (lows_m15[i]["price"] + lows_m15[i+1]["price"]) / 2, 2
            c5 = {"eqh": f"{self._safe_round(eqh_price)} ({eqh_count}x)" if eqh_count else "NONE", "eql": f"{self._safe_round(eql_price)} ({eql_count}x)" if eql_count else "NONE", "idm": self._safe_round(highs_m15[-2]["price"] if len(highs_m15) > 1 else sw_h), "draw": "EXTERNAL" if (curr_p is not None and bsl is not None and sw_l is not None and abs(curr_p - bsl) < abs(curr_p - (sw_l + 0.5*rng))) else "INTERNAL"}
            pdh, pdl = (self._safe_round(df_d1["high"].iloc[-2]) if len(df_d1) > 1 else None), (self._safe_round(df_d1["low"].iloc[-2]) if len(df_d1) > 1 else None)
            c6 = {"pdh": pdh, "pdl": pdl, "asia_h": self._safe_round(df_m15["high"].tail(24).max()), "asia_l": self._safe_round(df_m15["low"].tail(24).min()), "london_h": self._safe_round(df_m15["high"].tail(12).max()), "london_l": self._safe_round(df_m15["low"].tail(12).min())}
            arrays = self.compute_pd_arrays(df_m15)
            today_830 = now_ny.replace(hour=8, minute=30, second=0, microsecond=0)
            ny_open_830 = None
            for i in range(len(df_m5)):
                if "time" in df_m5.columns:
                    t_val = df_m5["time"].iloc[i]
                    if isinstance(t_val, pd.Timestamp):
                        t_ny = t_val.tz_localize("UTC").tz_convert(tz_ny) if t_val.tzinfo is None else t_val.tz_convert(tz_ny)
                        if t_ny >= today_830 and ny_open_830 is None: ny_open_830 = df_m5["open"].iloc[i]

            t_time = now_ny.time()
            kz = "OFF"
            if time(2,0) <= t_time <= time(5,0): kz = "LONDON"
            elif time(8,30) <= t_time <= time(12,0): kz = "NY AM"
            elif time(13,30) <= t_time <= time(16,0): kz = "NY PM"

            amd_phase = "ACCUMULATION"
            if 0 <= now_ny.hour < 8: amd_phase = "ACCUMULATION"
            elif 8 <= now_ny.hour < 10: amd_phase = "MANIPULATION"
            else: amd_phase = "DISTRIBUTION"

            c11 = {"midnight": "-", "ny830": self._safe_round(ny_open_830) if (now_ny >= today_830 and ny_open_830) else "Pending 08:30 EST", "killzone": kz, "est": now_ny.strftime("%H:%M:%S"), "macro": "ACTIVE" if (time(9,50) <= t_time <= time(10,10) or time(10,50) <= t_time <= time(11,10)) else "INACTIVE"}
            
            matrix = self._sanitize({"symbol": symbol, "card_1": {"m5": s_m5, "m15": s_m15, "h1": s_h1, "h4": s_h4, "d1": s_d1}, "card_2": c2, "card_3": c3, "card_4": c4, "card_5": c5, "card_6": c6, "card_7": {"obs": arrays["obs"], "mitigation": arrays["mitigation"], "propulsion": arrays["propulsion"]}, "card_8": {"breakers": []}, "card_9": {"fvgs": arrays["fvgs"], "ifvgs": arrays["ifvgs"], "bprs": arrays["bprs"]}, "card_10": {"amd": amd_phase, "mmxm": "MMBM" if s_h4["trend"] == "BULLISH" else "MMSM"}, "card_11": c11, "card_12": {"status": "AWAITING FEED"}})
            matrix["setups"] = self.generate_setups(matrix)
            return matrix
        except Exception as e: return {"error": str(e)}

    def analyze(self, df: pd.DataFrame, **kwargs) -> Dict[str, Any]:
        return self.analyze_matrix(symbol="UNKNOWN", df_m5=kwargs.get("df_m5", df), df_m15=df, df_h1=kwargs.get("df_h1", df), df_h4=kwargs.get("df_h4", df), df_d1=kwargs.get("df_d1", df))

IndicatorEngine = SMCEngine
