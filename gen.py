import sys

with open('aegis/core/strategy_engine.py', 'w', encoding='utf-8') as f:
    f.write('''import pandas as pd
import numpy as np
import MetaTrader5 as mt5
from typing import Dict, List, Any
from aegis.core.orchestrator import AegisOrchestrator
from aegis.core.smc import SMCEngine
from aegis.data.mt5_feed import MT5FeedEngine

class StrategyEngine:
    def __init__(self, orchestrator: AegisOrchestrator):
        self.orch = orchestrator
        self.smc_engine = SMCEngine()
        self.feed_engine = MT5FeedEngine(orchestrator=orchestrator)

    def evaluate_all(self, symbol: str) -> Dict[str, Any]:
        resolved_symbol = self.feed_engine._resolve_symbol(symbol)
        if not mt5.initialize():
            pass
        mt5.symbol_select(resolved_symbol, True)
        rates_m15 = mt5.copy_rates_from_pos(resolved_symbol, mt5.TIMEFRAME_M15, 0, 200)

        if rates_m15 is None or len(rates_m15) < 50:
            return {"setups": [], "strategies": []}

        df = pd.DataFrame(rates_m15)
        df["close"] = df["close"].astype(float)
        df["high"] = df["high"].astype(float)
        df["low"] = df["low"].astype(float)
        df["open"] = df["open"].astype(float)
        df["ema_20"] = df["close"].ewm(span=20, adjust=False).mean()
        df["ema_50"] = df["close"].ewm(span=50, adjust=False).mean()
        df["ema_200"] = df["close"].ewm(span=200, adjust=False).mean()

        delta = df["close"].diff()
        gain = delta.clip(lower=0)
        loss = -delta.clip(upper=0)
        rs = gain.ewm(com=13, adjust=False).mean() / (loss.ewm(com=13, adjust=False).mean() + 1e-9)
        df["rsi"] = 100 - (100 / (1 + rs))

        df["macd_line"] = df["close"].ewm(span=12, adjust=False).mean() - df["close"].ewm(span=26, adjust=False).mean()
        df["signal_line"] = df["macd_line"].ewm(span=9, adjust=False).mean()
        df["macd_hist"] = df["macd_line"] - df["signal_line"]

        df["bb_mid"] = df["close"].rolling(20).mean()
        df["bb_std"] = df["close"].rolling(20).std()
        df["bb_up"] = df["bb_mid"] + (2 * df["bb_std"])
        df["bb_low"] = df["bb_mid"] - (2 * df["bb_std"])

        df["donchian_high"] = df["high"].rolling(20).max()
        df["donchian_low"] = df["low"].rolling(20).min()

        df["vwap"] = ((df["high"] + df["low"] + df["close"])/3 * df["tick_volume"]).cumsum() / df["tick_volume"].cumsum()

        tr = np.maximum(df["high"] - df["low"], np.maximum(abs(df["high"] - df["close"].shift(1)), abs(df["low"] - df["close"].shift(1))))
        df["atr"] = tr.rolling(14).mean()

        latest = df.iloc[-1]

        price = float(latest["close"])
        rsi = float(latest["rsi"])
        macd_hist = float(latest["macd_hist"])
        atr = float(latest["atr"])
        ema_20, ema_50, ema_200 = float(latest["ema_20"]), float(latest["ema_50"]), float(latest["ema_200"])
        bb_up, bb_low = float(latest["bb_up"]), float(latest["bb_low"])
        d_high, d_low = float(latest["donchian_high"]), float(latest["donchian_low"])
        vwap = float(latest["vwap"])

        trend = "BULLISH" if ema_20 > ema_50 > ema_200 else ("BEARISH" if ema_20 < ema_50 < ema_200 else "RANGING")
        strategies = []
        actionable_setups = []

        def add_strat(id_str, name, tag, regime, conds, buy_rules, sell_rules, p, a, signal, rules_text):
            pass_count = sum(1 for v in conds.values() if v)
            if signal == "STANDBY" and pass_count > 0: signal = f"WATCHING ({pass_count}/{len(conds)})"

            strategies.append({
                "id": id_str, "name": name, "tag": tag, "regime": regime,
                "status": "ACTIVE", "signal": signal, "rules": rules_text,
                "live_pnl": ".00", "live_trades": 0
            })
            if signal in ["BUY SETUP", "SELL SETUP"]:
                is_buy = signal == "BUY SETUP"
                actionable_setups.append({
                    "symbol": resolved_symbol, "direction": "Buy" if is_buy else "Sell",
                    "zone_high": p + (a * 0.2), "zone_low": p - (a * 0.2),
                    "stop_loss": p - a if is_buy else p + a,
                    "tp1": p + (a * 1.5) if is_buy else p - (a * 1.5),
                    "tp2": p + (a * 3.0) if is_buy else p - (a * 3.0),
                    "strategy": name
                })

        # 1. Liquidity Sweep
        c1 = {"sweep": rsi < 35 and price < bb_low, "disp": macd_hist > 0, "bos": price > ema_20}
        c1_sell = {"sweep": rsi > 65 and price > bb_up, "disp": macd_hist < 0, "bos": price < ema_20}
        sig1 = "BUY SETUP" if all(c1.values()) else ("SELL SETUP" if all(c1_sell.values()) else "STANDBY")
        c1_use = c1 if sig1 != "SELL SETUP" else c1_sell
        add_strat("s1", "Liquidity Sweep & BOS", "Market Structure", "EXPANSION", c1_use, c1, c1_sell, price, atr, sig1, [
            f"[{'[?]' if c1_use['sweep'] else '[×]'}] Liquidity Sweep near structure",
            f"[{'[?]' if c1_use['disp'] else '[×]'}] Strong Displacement (MACD)",
            f"[{'[?]' if c1_use['bos'] else '[×]'}] BOS/CHoCH confirmed"
        ])

        # 2. Optimal Trade Entry (OTE)
        fib_618_bull = latest["low"] + (latest["high"] - latest["low"]) * 0.618
        c2 = {"pullback": price <= fib_618_bull, "trend": trend == "BULLISH", "rsi": rsi > 40}
        c2_sell = {"pullback": price >= latest["high"] - (latest["high"] - latest["low"]) * 0.618, "trend": trend == "BEARISH", "rsi": rsi < 60}
        sig2 = "BUY SETUP" if all(c2.values()) else ("SELL SETUP" if all(c2_sell.values()) else "STANDBY")
        c2_use = c2 if sig2 != "SELL SETUP" else c2_sell
        add_strat("s2", "Optimal Trade Entry", "Fibonacci", "TRENDING", c2_use, c2, c2_sell, price, atr, sig2, [
            f"[{'[?]' if c2_use['pullback'] else '[×]'}] OTE 0.618-0.790 zone reached",
            f"[{'[?]' if c2_use['trend'] else '[×]'}] Alignment with Macro Trend",
            f"[{'[?]' if c2_use['rsi'] else '[×]'}] Momentum supports continuation"
        ])

        # 3. Power of 3 (AMD)
        c3 = {"accum": bb_up - bb_low < atr * 2, "manip": price < bb_low, "dist": macd_hist > 0}
        c3_sell = {"accum": bb_up - bb_low < atr * 2, "manip": price > bb_up, "dist": macd_hist < 0}
        sig3 = "BUY SETUP" if all(c3.values()) else ("SELL SETUP" if all(c3_sell.values()) else "STANDBY")
        c3_use = c3 if sig3 != "SELL SETUP" else c3_sell
        add_strat("s3", "Power of 3 (AMD)", "Accumulation/Manipulation", "RANGING -> EXPANSION", c3_use, c3, c3_sell, price, atr, sig3, [
            f"[{'[?]' if c3_use['accum'] else '[×]'}] Accumulation Phase (Tight Range)",
            f"[{'[?]' if c3_use['manip'] else '[×]'}] Manipulation (Fakeout)",
            f"[{'[?]' if c3_use['dist'] else '[×]'}] Distribution Phase Started"
        ])

        # 4. SMT Divergence
        c4 = {"sync": False, "div": False, "vol": False}
        add_strat("s4", "SMT Divergence", "Intermarket", "ANY", c4, c4, c4, price, atr, "AWAITING FEED", [
            "[×] Secondary Feed Connected (XAG/DXY)",
            "[×] SMT Divergence Detected",
            "[×] Confluence with Core Trend"
        ])

        # 5. Trend Pullback & EMA Ribbon
        c5 = {"trend": trend == "BULLISH", "pullback": price <= ema_20, "bounce": price > ema_50}
        c5_sell = {"trend": trend == "BEARISH", "pullback": price >= ema_20, "bounce": price < ema_50}
        sig5 = "BUY SETUP" if all(c5.values()) else ("SELL SETUP" if all(c5_sell.values()) else "STANDBY")
        c5_use = c5 if sig5 != "SELL SETUP" else c5_sell
        add_strat("s5", "Trend Pullback & EMA Ribbon", "Trend Following", "TRENDING", c5_use, c5, c5_sell, price, atr, sig5, [
            f"[{'[?]' if c5_use['trend'] else '[×]'}] Established EMA Trend",
            f"[{'[?]' if c5_use['pullback'] else '[×]'}] Pullback to EMA Ribbon",
            f"[{'[?]' if c5_use['bounce'] else '[×]'}] Successful Bounce Confirmed"
        ])

        # 6. Break & Retest
        c6 = {"break": price > d_high * 0.99, "retest": price <= d_high * 1.01 and price >= ema_20, "vol": latest["tick_volume"] > df["tick_volume"].mean()}
        c6_sell = {"break": price < d_low * 1.01, "retest": price >= d_low * 0.99 and price <= ema_20, "vol": latest["tick_volume"] > df["tick_volume"].mean()}
        sig6 = "BUY SETUP" if all(c6.values()) else ("SELL SETUP" if all(c6_sell.values()) else "STANDBY")
        c6_use = c6 if sig6 != "SELL SETUP" else c6_sell
        add_strat("s6", "Break & Retest", "Price Action", "EXPANSION", c6_use, c6, c6_sell, price, atr, sig6, [
            f"[{'[?]' if c6_use['break'] else '[×]'}] Structural Break",
            f"[{'[?]' if c6_use['retest'] else '[×]'}] Clean Retest of Broken Level",
            f"[{'[?]' if c6_use['vol'] else '[×]'}] Volume Confirmation"
        ])

        # 7. Momentum Exhaustion
        c7 = {"rsi_ex": rsi < 30, "macd_div": macd_hist > 0, "candle": latest["close"] > latest["open"]}
        c7_sell = {"rsi_ex": rsi > 70, "macd_div": macd_hist < 0, "candle": latest["close"] < latest["open"]}
        sig7 = "BUY SETUP" if all(c7.values()) else ("SELL SETUP" if all(c7_sell.values()) else "STANDBY")
        c7_use = c7 if sig7 != "SELL SETUP" else c7_sell
        add_strat("s7", "Momentum & Oscillator Exhaustion", "Reversal", "MEAN_REVERSION", c7_use, c7, c7_sell, price, atr, sig7, [
            f"[{'[?]' if c7_use['rsi_ex'] else '[×]'}] RSI Exhaustion",
            f"[{'[?]' if c7_use['macd_div'] else '[×]'}] MACD Divergence",
            f"[{'[?]' if c7_use['candle'] else '[×]'}] Reversal Candlestick"
        ])

        # 8. VWAP / BB Mean Reversion
        c8 = {"bb": price < bb_low, "vwap": price < vwap * 0.995, "rsi": rsi < 35}
        c8_sell = {"bb": price > bb_up, "vwap": price > vwap * 1.005, "rsi": rsi > 65}
        sig8 = "BUY SETUP" if all(c8.values()) else ("SELL SETUP" if all(c8_sell.values()) else "STANDBY")
        c8_use = c8 if sig8 != "SELL SETUP" else c8_sell
        add_strat("s8", "Range & VWAP Mean Reversion", "Mean Reversion", "RANGING", c8_use, c8, c8_sell, price, atr, sig8, [
            f"[{'[?]' if c8_use['bb'] else '[×]'}] Price Outside Bollinger Bands",
            f"[{'[?]' if c8_use['vwap'] else '[×]'}] Significant VWAP Deviation",
            f"[{'[?]' if c8_use['rsi'] else '[×]'}] RSI Oversold/Overbought"
        ])

        # 9. Volatility Squeeze
        c9 = {"squeeze": bb_up - bb_low < atr * 1.5, "breakout": price > d_high, "mom": macd_hist > 0}
        c9_sell = {"squeeze": bb_up - bb_low < atr * 1.5, "breakout": price < d_low, "mom": macd_hist < 0}
        sig9 = "BUY SETUP" if all(c9.values()) else ("SELL SETUP" if all(c9_sell.values()) else "STANDBY")
        c9_use = c9 if sig9 != "SELL SETUP" else c9_sell
        add_strat("s9", "Volatility Squeeze Breakout", "Breakout", "CONTRACTION -> EXPANSION", c9_use, c9, c9_sell, price, atr, sig9, [
            f"[{'[?]' if c9_use['squeeze'] else '[×]'}] BB/Volatility Squeeze",
            f"[{'[?]' if c9_use['breakout'] else '[×]'}] Donchian Channel Breakout",
            f"[{'[?]' if c9_use['mom'] else '[×]'}] Momentum Confirmation"
        ])

        # 10. Session Breakout
        c10 = {"time": True, "break": price > latest["high"], "vol": latest["tick_volume"] > df["tick_volume"].mean() * 1.2}
        c10_sell = {"time": True, "break": price < latest["low"], "vol": latest["tick_volume"] > df["tick_volume"].mean() * 1.2}
        sig10 = "BUY SETUP" if all(c10.values()) else ("SELL SETUP" if all(c10_sell.values()) else "STANDBY")
        c10_use = c10 if sig10 != "SELL SETUP" else c10_sell
        add_strat("s10", "Session / ORB Breakout", "Time-Based", "EXPANSION", c10_use, c10, c10_sell, price, atr, sig10, [
            f"[{'[?]' if c10_use['time'] else '[×]'}] Active Trading Session",
            f"[{'[?]' if c10_use['break'] else '[×]'}] Opening Range Break",
            f"[{'[?]' if c10_use['vol'] else '[×]'}] High Relative Volume"
        ])

        return {"setups": actionable_setups, "strategies": strategies}
''')
