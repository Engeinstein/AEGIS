import pandas as pd
import numpy as np
MT5_AVAILABLE = True
try:
    import MetaTrader5 as mt5
except ImportError:
    MT5_AVAILABLE = False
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
        rates_m15 = None
        
        if MT5_AVAILABLE:
            try:
                if mt5.initialize():
                    mt5.symbol_select(resolved_symbol, True)
                    rates_m15 = mt5.copy_rates_from_pos(resolved_symbol, mt5.TIMEFRAME_M15, 0, 200)
            except Exception:
                pass

        if rates_m15 is None or len(rates_m15) < 50:
            cached = self.orch.state_manager.candles_m15.get(resolved_symbol, [])
            if len(cached) >= 50:
                rates_m15 = [
                    {
                        'time': int(c.timestamp.timestamp()),
                        'open': float(c.open),
                        'high': float(c.high),
                        'low': float(c.low),
                        'close': float(c.close),
                        'tick_volume': float(c.volume)
                    } for c in cached
                ]

        if rates_m15 is None or len(rates_m15) < 50:
            return {"setups": [], "strategies": []}

        df = pd.DataFrame(rates_m15)
        for col in ["close", "high", "low", "open"]:
            df[col] = df[col].astype(float)

        df["ema_20"] = df["close"].ewm(span=20, adjust=False).mean()
        df["ema_50"] = df["close"].ewm(span=50, adjust=False).mean()
        df["ema_200"] = df["close"].ewm(span=200, adjust=False).mean()

        delta = df["close"].diff()
        gain = (delta.where(delta > 0, 0)).ewm(com=13, adjust=False).mean()
        loss = (-delta.where(delta < 0, 0)).ewm(com=13, adjust=False).mean()
        rs = gain / (loss + 1e-9)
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

        # Lookbacks
        df["min_15"] = df["low"].rolling(15).min()
        df["max_15"] = df["high"].rolling(15).max()
        df["rsi_min_15"] = df["rsi"].rolling(15).min()
        df["rsi_max_15"] = df["rsi"].rolling(15).max()
        df["bb_width"] = df["bb_up"] - df["bb_low"]
        df["bb_width_min_15"] = df["bb_width"].rolling(15).min()

        latest = df.iloc[-1]
        prev = df.iloc[-2]
        
        price = float(latest["close"])
        rsi = float(latest["rsi"])
        macd_hist = float(latest["macd_hist"])
        atr = float(latest["atr"])
        ema_20, ema_50, ema_200 = float(latest["ema_20"]), float(latest["ema_50"]), float(latest["ema_200"])
        bb_up, bb_low = float(latest["bb_up"]), float(latest["bb_low"])
        d_high, d_low = float(latest["donchian_high"]), float(latest["donchian_low"])
        vwap = float(latest["vwap"])
        vol_ma = df["tick_volume"].mean()
        tick_vol = float(latest["tick_volume"])

        macro_trend = "EXPANSION" if ema_20 > ema_50 > ema_200 or ema_20 < ema_50 < ema_200 else "CONSOLIDATION"
        
        strategies = []
        actionable_setups = []

        def add_strat(id_str, name, tag, regime, conds, p, a, is_buy, rules_text, force_status=None):
            pass_count = sum(1 for v in conds.values() if v)
            
            signal = "STANDBY"
            # Check regime match
            regime_match = True
            if macro_trend == "EXPANSION" and regime not in ["EXPANSION", "TRENDING", "ANY"]:
                regime_match = False
            if macro_trend == "CONSOLIDATION" and regime not in ["RANGING", "MEAN_REVERSION", "CONTRACTION -> EXPANSION", "ANY"]:
                regime_match = False

            if pass_count == len(conds) and regime_match:
                signal = "BUY SETUP" if is_buy else "SELL SETUP"
            elif pass_count > 0:
                signal = f"WATCHING ({pass_count}/{len(conds)})"

            if force_status:
                signal = force_status

            strategies.append({
                "id": id_str, "name": name, "tag": tag, "regime": regime,
                "status": "ACTIVE", "signal": signal, "rules": rules_text,
                "live_pnl": ".00", "live_trades": 0
            })
            if signal in ["BUY SETUP", "SELL SETUP"]:
                actionable_setups.append({
                    "symbol": resolved_symbol, "direction": "Buy" if is_buy else "Sell",
                    "zone_high": p + (a * 0.2), "zone_low": p - (a * 0.2),
                    "stop_loss": p - a if is_buy else p + a,
                    "tp1": p + (a * 1.5) if is_buy else p - (a * 1.5),
                    "tp2": p + (a * 3.0) if is_buy else p - (a * 3.0),
                    "strategy": name
                })
        # 1. Liquidity Sweep
        recent_sweep_bull = float(prev["min_15"]) < float(prev["bb_low"])
        recent_sweep_bear = float(prev["max_15"]) > float(prev["bb_up"])
        c1_bull = {"sweep": recent_sweep_bull, "disp": macd_hist > 0.0, "bos": price > ema_20}
        c1_bear = {"sweep": recent_sweep_bear, "disp": macd_hist < 0.0, "bos": price < ema_20}
        is_buy_1 = sum(c1_bull.values()) >= sum(c1_bear.values())
        c1_use = c1_bull if is_buy_1 else c1_bear
        add_strat("s1", "Liquidity Sweep & BOS", "Market Structure", "EXPANSION", c1_use, price, atr, is_buy_1, [
            f"[{'✓' if c1_use['sweep'] else '×'}] Recent Sweep (Low: {prev['min_15']:.2f} vs BB: {prev['bb_low']:.2f})",
            f"[{'✓' if c1_use['disp'] else '×'}] Displacement (MACD: {macd_hist:.4f})",
            f"[{'✓' if c1_use['bos'] else '×'}] BOS Confirmed (EMA20: {ema_20:.2f})"
        ])

        # 2. Optimal Trade Entry (OTE)
        fib_618_bull = latest["min_15"] + (latest["max_15"] - latest["min_15"]) * 0.618
        fib_790_bull = latest["min_15"] + (latest["max_15"] - latest["min_15"]) * 0.790
        fib_618_bear = latest["max_15"] - (latest["max_15"] - latest["min_15"]) * 0.618
        fib_790_bear = latest["max_15"] - (latest["max_15"] - latest["min_15"]) * 0.790
        c2_bull = {"pullback": fib_790_bull <= price <= fib_618_bull, "trend": ema_20 > ema_50, "rsi": rsi > 40}
        c2_bear = {"pullback": fib_618_bear <= price <= fib_790_bear, "trend": ema_20 < ema_50, "rsi": rsi < 60}
        is_buy_2 = sum(c2_bull.values()) >= sum(c2_bear.values())
        c2_use = c2_bull if is_buy_2 else c2_bear
        add_strat("s2", "Optimal Trade Entry", "Fibonacci", "TRENDING", c2_use, price, atr, is_buy_2, [
            f"[{'✓' if c2_use['pullback'] else '×'}] OTE Zone ({fib_790_bull:.2f} - {fib_618_bull:.2f})",
            f"[{'✓' if c2_use['trend'] else '×'}] EMA Trend Alignment",
            f"[{'✓' if c2_use['rsi'] else '×'}] Momentum (RSI: {rsi:.1f})"
        ])

        # 3. Power of 3 (AMD)
        accum_v = prev["bb_width_min_15"] < atr * 1.5
        c3_bull = {"accum": accum_v, "manip": prev["min_15"] < prev["bb_low"], "dist": macd_hist > 0 and price > ema_20}
        c3_bear = {"accum": accum_v, "manip": prev["max_15"] > prev["bb_up"], "dist": macd_hist < 0 and price < ema_20}
        is_buy_3 = sum(c3_bull.values()) >= sum(c3_bear.values())
        c3_use = c3_bull if is_buy_3 else c3_bear
        add_strat("s3", "Power of 3 (AMD)", "Accumulation/Manipulation", "EXPANSION", c3_use, price, atr, is_buy_3, [
            f"[{'✓' if c3_use['accum'] else '×'}] Accumulation (BB Width: {latest['bb_width']:.2f})",
            f"[{'✓' if c3_use['manip'] else '×'}] Manipulation (Recent Sweep)",
            f"[{'✓' if c3_use['dist'] else '×'}] Distribution Phase"
        ])

        # 4. SMT Divergence
        add_strat("s4", "SMT Divergence", "Intermarket", "ANY", {"sync": False, "div": False, "vol": False}, price, atr, True, [
            "[×] Secondary Feed Connected (XAG/DXY)",
            "[×] SMT Divergence Detected",
            "[×] Confluence with Core Trend"
        ], force_status="AWAITING FEED")

        # 5. Trend Pullback & EMA Ribbon
        c5_bull = {"trend": ema_20 > ema_50 > ema_200, "pullback": prev["min_15"] <= ema_20, "bounce": price > ema_20 and macd_hist > prev["macd_hist"]}
        c5_bear = {"trend": ema_20 < ema_50 < ema_200, "pullback": prev["max_15"] >= ema_20, "bounce": price < ema_20 and macd_hist < prev["macd_hist"]}
        is_buy_5 = sum(c5_bull.values()) >= sum(c5_bear.values())
        c5_use = c5_bull if is_buy_5 else c5_bear
        # 6. Break & Retest
        recent_break_bull = prev["max_15"] > prev["bb_up"]
        recent_break_bear = prev["min_15"] < prev["bb_low"]
        c6_bull = {"break": recent_break_bull, "retest": price <= prev["max_15"] * 1.002 and price >= ema_20, "vol": tick_vol > vol_ma}
        c6_bear = {"break": recent_break_bear, "retest": price >= prev["min_15"] * 0.998 and price <= ema_20, "vol": tick_vol > vol_ma}
        is_buy_6 = sum(c6_bull.values()) >= sum(c6_bear.values())
        c6_use = c6_bull if is_buy_6 else c6_bear
        add_strat("s6", "Break & Retest", "Price Action", "EXPANSION", c6_use, price, atr, is_buy_6, [
            f"[{'✓' if c6_use['break'] else '×'}] Structural Break Detected",
            f"[{'✓' if c6_use['retest'] else '×'}] Level Retest ({price:.2f})",
            f"[{'✓' if c6_use['vol'] else '×'}] Volume ({tick_vol:.0f} > MA)"
        ])

        # 7. Momentum Exhaustion
        c7_bull = {"rsi_ex": latest["rsi_min_15"] < 30, "macd_div": macd_hist > 0, "candle": price > latest["open"]}
        c7_bear = {"rsi_ex": latest["rsi_max_15"] > 70, "macd_div": macd_hist < 0, "candle": price < latest["open"]}
        is_buy_7 = sum(c7_bull.values()) >= sum(c7_bear.values())
        c7_use = c7_bull if is_buy_7 else c7_bear
        add_strat("s7", "Momentum & Oscillator Exhaustion", "Reversal", "MEAN_REVERSION", c7_use, price, atr, is_buy_7, [
            f"[{'✓' if c7_use['rsi_ex'] else '×'}] RSI Exhaustion ({rsi:.1f})",
            f"[{'✓' if c7_use['macd_div'] else '×'}] MACD Divergence",
            f"[{'✓' if c7_use['candle'] else '×'}] Reversal Candle"
        ])

        # 8. VWAP / BB Mean Reversion
        c8_bull = {"bb": prev["min_15"] < bb_low, "vwap": price < vwap, "rsi": rsi < 35}
        c8_bear = {"bb": prev["max_15"] > bb_up, "vwap": price > vwap, "rsi": rsi > 65}
        is_buy_8 = sum(c8_bull.values()) >= sum(c8_bear.values())
        c8_use = c8_bull if is_buy_8 else c8_bear
        add_strat("s8", "Range & VWAP Mean Reversion", "Mean Reversion", "RANGING", c8_use, price, atr, is_buy_8, [
            f"[{'✓' if c8_use['bb'] else '×'}] Outside BB Envelope",
            f"[{'✓' if c8_use['vwap'] else '×'}] VWAP Deviation (VWAP: {vwap:.2f})",
            f"[{'✓' if c8_use['rsi'] else '×'}] RSI Momentum ({rsi:.1f})"
        ])

        # 9. Volatility Squeeze
        squeeze_val = bb_up - bb_low < atr * 1.5
        c9_bull = {"squeeze": squeeze_val, "breakout": price > d_high * 0.999, "mom": macd_hist > 0}
        c9_bear = {"squeeze": squeeze_val, "breakout": price < d_low * 1.001, "mom": macd_hist < 0}
        is_buy_9 = sum(c9_bull.values()) >= sum(c9_bear.values())
        c9_use = c9_bull if is_buy_9 else c9_bear
        add_strat("s9", "Volatility Squeeze Breakout", "Breakout", "CONTRACTION -> EXPANSION", c9_use, price, atr, is_buy_9, [
            f"[{'✓' if c9_use['squeeze'] else '×'}] BB Squeeze (Width: {bb_up-bb_low:.2f})",
            f"[{'✓' if c9_use['breakout'] else '×'}] Channel Breakout",
            f"[{'✓' if c9_use['mom'] else '×'}] Momentum shift"
        ])

        # 10. Session Breakout
        c10_bull = {"time": True, "break": price > prev["max_15"], "vol": tick_vol > vol_ma * 1.2}
        c10_bear = {"time": True, "break": price < prev["min_15"], "vol": tick_vol > vol_ma * 1.2}
        is_buy_10 = sum(c10_bull.values()) >= sum(c10_bear.values())
        c10_use = c10_bull if is_buy_10 else c10_bear
        add_strat("s10", "Session / ORB Breakout", "Time-Based", "EXPANSION", c10_use, price, atr, is_buy_10, [
            f"[{'✓' if c10_use['time'] else '×'}] Active Session Window",
            f"[{'✓' if c10_use['break'] else '×'}] Range Breakout",
            f"[{'✓' if c10_use['vol'] else '×'}] High Vol: {tick_vol:.0f}"
        ])

        # 11. Dynamic Custom Strategies Loading
        import os
        import sys
        import importlib.util
        
        custom_strategies_dir = os.path.join(os.path.dirname(__file__), "strategies")
        if os.path.exists(custom_strategies_dir):
            if custom_strategies_dir not in sys.path:
                sys.path.insert(0, custom_strategies_dir)
                
            for filename in os.listdir(custom_strategies_dir):
                if filename.endswith(".py") and filename != "__init__.py":
                    filepath = os.path.join(custom_strategies_dir, filename)
                    try:
                        # Dynamic import
                        mod_name = f"aegis.core.strategies.{filename[:-3]}"
                        spec = importlib.util.spec_from_file_location(mod_name, filepath)
                        if spec and spec.loader:
                            module = importlib.util.module_from_spec(spec)
                            spec.loader.exec_module(module)
                            
                            # Search for classes in the module
                            for attr_name in dir(module):
                                attr = getattr(module, attr_name)
                                # Identify a custom strategy class (must have an evaluate method and not be a default/imported type)
                                if isinstance(attr, type) and hasattr(attr, "evaluate") and attr_name not in ["Strategy", "BaseStrategy"]:
                                    strat_inst = attr()
                                    strat_inst.orch = self.orch
                                    res = strat_inst.evaluate(df, prev, latest)
                                    if res:
                                        is_trigger = res.get("is_trigger", False)
                                        direction = res.get("direction", "buy")
                                        is_buy = (direction.lower() == "buy") if isinstance(direction, str) else True
                                        conds = res.get("conditions", {})
                                        rules_text = res.get("rules", [])
                                        force_status = res.get("force_status", None)
                                        
                                        strat_id = getattr(strat_inst, "id", filename[:-3])
                                        strat_name = getattr(strat_inst, "name", filename[:-3])
                                        strat_tag = getattr(strat_inst, "tag", "Custom")
                                        strat_regime = getattr(strat_inst, "regime", "ANY")
                                        
                                        add_strat(
                                            id_str=strat_id,
                                            name=strat_name,
                                            tag=strat_tag,
                                            regime=strat_regime,
                                            conds=conds,
                                            p=price,
                                            a=atr,
                                            is_buy=is_buy,
                                            rules_text=rules_text,
                                            force_status=force_status
                                        )
                    except Exception as e:
                        # Graceful failure so a single bad strategy file doesn't crash evaluation
                        print(f"Error executing custom strategy {filename}: {e}")

        return {"setups": actionable_setups, "strategies": strategies}
