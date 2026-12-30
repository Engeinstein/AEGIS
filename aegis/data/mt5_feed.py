import asyncio
from datetime import datetime
from typing import Optional, List, Dict, Any
import numpy as np
import pandas as pd

from aegis.config import settings
from aegis.core.orchestrator import AegisOrchestrator
from aegis.core.bus import bus
from aegis.schemas.market import Candle

try:
    import MetaTrader5 as mt5
    MT5_AVAILABLE = True
except ImportError:
    MT5_AVAILABLE = False


class MT5FeedEngine:
    def __init__(self, orchestrator: AegisOrchestrator, symbols: Optional[List[str]] = None):
        self.orchestrator = orchestrator
        self.symbols = symbols or ["XAUUSD"]
        self.is_running = False
        self.connected = False
        self._task: Optional[asyncio.Task] = None
        self.last_candle_time: Dict[str, datetime] = {}
        self.latest_ticks: Dict[str, Dict[str, Any]] = {}
        self.daily_opens: Dict[str, float] = {}

    def connect(self) -> bool:
        if not MT5_AVAILABLE:
            print("[MT5 Feed] MetaTrader5 package is not available.")
            return False

        if settings.mt5_path:
            init_ok = mt5.initialize(path=settings.mt5_path)
        else:
            init_ok = mt5.initialize()

        if not init_ok:
            err = mt5.last_error()
            print(f"[MT5 Feed] Failed to initialize MT5 terminal: {err}")
            return False

        if settings.mt5_account and settings.mt5_password and settings.mt5_server:
            login_ok = mt5.login(
                login=settings.mt5_account,
                password=settings.mt5_password,
                server=settings.mt5_server,
            )
            if not login_ok:
                print(f"[MT5 Feed] Login failed for account {settings.mt5_account}: {mt5.last_error()}")
                return False

        self.connected = True
        account_info = mt5.account_info()
        if account_info:
            print(f"[MT5 Feed] Connected to MT5 Account #{account_info.login} ({account_info.server}) | Balance: ${account_info.balance:,.2f} | Equity: ${account_info.equity:,.2f}")

        resolved_symbols = []
        for sym in self.symbols:
            real_sym = self._resolve_symbol(sym)
            info = mt5.symbol_info(real_sym)
            if info is not None:
                resolved_symbols.append(real_sym)
                mt5.symbol_select(real_sym, True)
                
                # Fetch daily open
                rates_d1 = mt5.copy_rates_from_pos(real_sym, mt5.TIMEFRAME_D1, 0, 1)
                if rates_d1 is not None and len(rates_d1) > 0:
                    self.daily_opens[real_sym] = float(rates_d1[0]["open"])
                    print(f"[MT5 Feed] Daily open for {real_sym}: {self.daily_opens[real_sym]}")
                else:
                    self.daily_opens[real_sym] = 0.0
                
                # Warm up historical bars
                self._warmup_history(real_sym)
            else:
                print(f"[MT5 Feed] Symbol {sym} not found/supported on this broker terminal. Skipping history warmup.")
        self.symbols = resolved_symbols
        return True

    def _resolve_symbol(self, symbol: str) -> str:
        """Resolves broker symbol suffix variations (e.g. XAUUSD -> XAUUSD.ecn or XAUUSD.m)."""
        if not MT5_AVAILABLE:
            return symbol

        info = mt5.symbol_info(symbol)
        if info is not None:
            return symbol

        base = symbol.replace(".ecn", "").replace(".m", "").replace(".pro", "")
        candidates = [base, f"{base}.ecn", f"{base}.m", f"{base}.pro", f"{base}.raw", f"{base}m"]
        if base == "XAUUSD":
            candidates.extend(["GOLD", "GOLD.ecn", "GOLD.m"])

        for cand in candidates:
            info = mt5.symbol_info(cand)
            if info is not None:
                return cand
        return symbol

    def _warmup_history(self, symbol: str, count: int = 300):
        tf_map = {
            "M5": mt5.TIMEFRAME_M5,
            "M15": mt5.TIMEFRAME_M15,
            "H1": mt5.TIMEFRAME_H1,
            "H4": mt5.TIMEFRAME_H4,
            "D1": mt5.TIMEFRAME_D1,
        }

        for tf_name, tf_code in tf_map.items():
            success = False
            for attempt in range(3):
                rates = mt5.copy_rates_from_pos(symbol, tf_code, 0, count)
                if rates is not None and len(rates) > 0:
                    for r in rates:
                        c = Candle(
                            timestamp=datetime.fromtimestamp(r["time"]),
                            open=float(r["open"]),
                            high=float(r["high"]),
                            low=float(r["low"]),
                            close=float(r["close"]),
                            volume=float(r["tick_volume"]),
                        )
                        self.orchestrator.state_manager.add_candle(symbol, tf_name, c)

                    self.last_candle_time[f"{symbol}_{tf_name}"] = datetime.fromtimestamp(rates[-1]["time"])
                    print(f"[MT5 Feed] Loaded {len(rates)} {tf_name} historical bars for {symbol}")
                    success = True
                    break
                else:
                    print(f"[MT5 Feed] Attempt {attempt+1} failed to load {tf_name} history for {symbol}...")
                    import time
                    time.sleep(1)
            
            if not success:
                print(f"[MT5 Feed] Critical: Failed to load {tf_name} history for {symbol} after 3 attempts.")

    async def start(self):
        if not self.connected:
            if not self.connect():
                print("[MT5 Feed] Could not connect to MT5 terminal. Feed loop aborted.")
                return

        self.is_running = True
        self._task = asyncio.create_task(self._poll_loop())
        print(f"[MT5 Feed] Live tick polling started for: {', '.join(self.symbols)}")

    async def stop(self):
        self.is_running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        if MT5_AVAILABLE and self.connected:
            mt5.shutdown()
        self.connected = False
        print("[MT5 Feed] Stopped.")

    async def _poll_loop(self):
        while self.is_running:
            try:
                for symbol in self.symbols:
                    tick = await asyncio.to_thread(mt5.symbol_info_tick, symbol)
                    if tick is None:
                        continue

                    bid = float(tick.bid)
                    ask = float(tick.ask)
                    spread = round(ask - bid, 3)

                    daily_open = self.daily_opens.get(symbol, 0.0)
                    if daily_open == 0.0:
                        rates_d1 = await asyncio.to_thread(mt5.copy_rates_from_pos, symbol, mt5.TIMEFRAME_D1, 0, 1)
                        if rates_d1 is not None and len(rates_d1) > 0:
                            daily_open = float(rates_d1[0]["open"])
                            self.daily_opens[symbol] = daily_open

                    pct_change = 0.0
                    if daily_open > 0.0:
                        pct_change = ((bid - daily_open) / daily_open) * 100.0

                    self.latest_ticks[symbol] = {
                        "symbol": symbol,
                        "bid": bid,
                        "ask": ask,
                        "spread": spread,
                        "pct_change": pct_change,
                        "timestamp": datetime.fromtimestamp(tick.time).isoformat(),
                    }

                    await self.orchestrator.update_tick_feed(symbol, bid, ask, atr=1.5)
                    await bus.publish("market_tick", self.latest_ticks[symbol])
                    await self._check_candle_close(symbol, bid, ask)

                await asyncio.sleep(0.5)
            except Exception as e:
                print(f"[MT5 Feed] Error in polling loop: {e}")
                await asyncio.sleep(2.0)

    async def _check_candle_close(self, symbol: str, current_bid: float, current_ask: float):
        rates = await asyncio.to_thread(mt5.copy_rates_from_pos, symbol, mt5.TIMEFRAME_M15, 0, 2)
        if rates is not None and len(rates) >= 2:
            last_closed_bar = rates[-2]
            bar_time = datetime.fromtimestamp(last_closed_bar["time"])
            key = f"{symbol}_M15"

            if key not in self.last_candle_time or bar_time > self.last_candle_time[key]:
                self.last_candle_time[key] = bar_time
                print(f"\n[MT5 Feed] [New M15 Candle Close Detected for {symbol} at {bar_time}]")

                c = Candle(
                    timestamp=bar_time,
                    open=float(last_closed_bar["open"]),
                    high=float(last_closed_bar["high"]),
                    low=float(last_closed_bar["low"]),
                    close=float(last_closed_bar["close"]),
                    volume=float(last_closed_bar["tick_volume"]),
                )
                self.orchestrator.state_manager.add_candle(symbol, "M15", c)

                print(f"[MT5 Feed] Triggering Autonomous Swarm Reasoning on live {symbol} bar close...")
                await self.orchestrator.run_cycle(symbol, current_bid, current_ask)
