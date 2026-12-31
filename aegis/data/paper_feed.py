import asyncio
import random
import httpx
import yfinance as yf
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
from aegis.config import settings
from aegis.core.orchestrator import AegisOrchestrator
from aegis.core.bus import bus
from aegis.schemas.market import Candle

# Yahoo Finance Symbol Mapper
SYMBOL_MAP = {
    "XAUUSD": "PAXG-USD",  # Spot Gold equivalent with full 24/7 intraday data
    "XAUUSD.ecn": "PAXG-USD",
    "GOLD": "PAXG-USD",
    "BTCUSD": "BTC-USD",
    "ETHUSD": "ETH-USD",
    "SOLUSD": "SOL-USD",
    "EURUSD": "EURUSD=X",
    "GBPUSD": "GBPUSD=X",
    "USDJPY": "USDJPY=X",
}

class PaperFeedEngine:
    def __init__(self, orchestrator: AegisOrchestrator, symbols: Optional[List[str]] = None):
        self.orchestrator = orchestrator
        self.symbols = symbols or ["XAUUSD"]
        self.is_running = False
        self._task: Optional[asyncio.Task] = None
        self.current_prices: Dict[str, float] = {}
        self.pct_changes: Dict[str, float] = {}
        self.last_sync_time: Dict[str, datetime] = {}
        self.accumulated_ticks: Dict[str, List[float]] = {}
        self.last_candle_time: Dict[str, datetime] = {}

    def _get_yahoo_ticker(self, symbol: str) -> str:
        base = symbol.split(".")[0]
        return SYMBOL_MAP.get(symbol, SYMBOL_MAP.get(base, symbol))

    async def start(self):
        if self.is_running:
            return
        self.is_running = True
        self._task = asyncio.create_task(self._background_runner())
        print(f"[Paper Feed] Startup initiated in background for symbols: {', '.join(self.symbols)}")

    async def _background_runner(self):
        try:
            # Warmup history first completely in the background
            for sym in self.symbols:
                try:
                    await self._warmup_history(sym)
                except Exception as e:
                    print(f"[Paper Feed] Warmup error for {sym}: {e}")
                if sym not in self.current_prices:
                    self.current_prices[sym] = 3500.0 if "XAU" in sym or "GOLD" in sym else (95000.0 if "BTC" in sym else 1.05)
            
            print(f"[Paper Feed] Warmup complete. Starting high-frequency live poll loop for: {', '.join(self.symbols)}")
            await self._poll_loop()
        except asyncio.CancelledError:
            pass
        except Exception as e:
            print(f"[Paper Feed] Background runner error: {e}")

    async def stop(self):
        self.is_running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        print("[Paper Feed] Stopped.")

    async def _warmup_history(self, symbol: str):
        print(f"[Paper Feed] Pre-warming historical candles for {symbol}...")
        ticker = self._get_yahoo_ticker(symbol)
        tf_ranges = {
            "M5": ("5m", "5d"),
            "M15": ("15m", "5d"),
            "H1": ("1h", "30d"),
            "D1": ("1d", "1y"),
            "H4": ("1h", "60d") # Grouped from 1h
        }
        
        for tf, (interval, range_str) in tf_ranges.items():
            success = await self._fetch_and_load_history(symbol, ticker, tf, interval, range_str)
            if not success:
                self._load_fallback_history(symbol, tf)

    async def _fetch_and_load_history(self, symbol: str, ticker: str, tf: str, interval: str, range_str: str) -> bool:
        try:
            period = range_str
            
            def download_history():
                t = yf.Ticker(ticker)
                return t.history(period=period, interval=interval)
            
            df = await asyncio.to_thread(download_history)
            if df.empty:
                return False
                
            candles = []
            for ts, row in df.iterrows():
                naive_ts = ts.to_pydatetime().replace(tzinfo=None)
                candles.append(Candle(
                    timestamp=naive_ts,
                    open=float(row["Open"]),
                    high=float(row["High"]),
                    low=float(row["Low"]),
                    close=float(row["Close"]),
                    volume=float(row["Volume"]) if "Volume" in row and not hasattr(row["Volume"], "__iter__") else 100.0
                ))
            
            if not candles:
                return False

            if tf == "H4":
                # Group 1h candles into H4
                h4_candles = []
                for k in range(0, len(candles), 4):
                    chunk = candles[k:k+4]
                    if not chunk: continue
                    h4_candles.append(Candle(
                        timestamp=chunk[0].timestamp,
                        open=chunk[0].open,
                        high=max(c.high for c in chunk),
                        low=min(c.low for c in chunk),
                        close=chunk[-1].close,
                        volume=sum(c.volume for c in chunk)
                    ))
                candles = h4_candles

            # Load into orchestrator
            for c in candles:
                self.orchestrator.state_manager.add_candle(symbol, tf, c)
            
            self.last_candle_time[f"{symbol}_{tf}"] = candles[-1].timestamp
            if tf == "M15":
                self.current_prices[symbol] = candles[-1].close
                
            print(f"[Paper Feed] Successfully pre-warmed {len(candles)} {tf} bars for {symbol}")
            return True
        except Exception as e:
            print(f"[Paper Feed] Failed to fetch historical {tf} for {symbol} via yfinance: {e}")
            return False

    def _load_fallback_history(self, symbol: str, tf: str):
        print(f"[Paper Feed] Loading generated fallback history for {symbol} ({tf})...")
        base = 3500.0 if "XAU" in symbol or "GOLD" in symbol else (95000.0 if "BTC" in symbol else 1.05)
        now = datetime.utcnow()
        count = 150
        delta = {"M5": 5, "M15": 15, "H1": 60, "H4": 240, "D1": 1440}[tf]
        
        candles = []
        curr = base
        for i in range(count):
            t = now - timedelta(minutes=(count - i) * delta)
            o = curr + random.uniform(-curr*0.001, curr*0.001)
            c = o + random.uniform(-curr*0.0015, curr*0.0015)
            candles.append(Candle(
                timestamp=t,
                open=o,
                high=max(o, c) + abs(random.uniform(0, curr*0.0005)),
                low=min(o, c) - abs(random.uniform(0, curr*0.0005)),
                close=c,
                volume=random.uniform(500.0, 5000.0)
            ))
            curr = c
            
        for candle in candles:
            self.orchestrator.state_manager.add_candle(symbol, tf, candle)
        self.last_candle_time[f"{symbol}_{tf}"] = candles[-1].timestamp
        if tf == "M15":
            self.current_prices[symbol] = candles[-1].close


    async def _poll_loop(self):
        while self.is_running:
            try:
                for symbol in self.symbols:
                    # Sync price with Yahoo Finance every 20 seconds, simulate random walks in between
                    now = datetime.utcnow()
                    ticker = self._get_yahoo_ticker(symbol)
                    
                    if symbol not in self.last_sync_time or (now - self.last_sync_time[symbol]).total_seconds() >= 20:
                        await self._sync_live_price(symbol, ticker)
                        self.last_sync_time[symbol] = now
                    else:
                        # Simulate small random walk tick
                        curr_p = self.current_prices.get(symbol, 3500.0)
                        pct = 0.00015 # 0.015% volatility step
                        p_diff = curr_p * random.normalvariate(0, pct)
                        self.current_prices[symbol] = round(curr_p + p_diff, 2)

                    bid = self.current_prices[symbol]
                    spread = 0.3 if "XAU" in symbol or "GOLD" in symbol else (5.0 if "BTC" in symbol else 0.00015)
                    ask = round(bid + spread, 5 if "EUR" in symbol else 2)
                    
                    # Store tick for candle closing aggregation
                    if symbol not in self.accumulated_ticks:
                        self.accumulated_ticks[symbol] = []
                    self.accumulated_ticks[symbol].append(bid)
                    
                    # Ingest tick into TradeLifecycleManager for real-time SL/TP checks
                    await self.orchestrator.update_tick_feed(symbol, bid, ask, atr=1.5)
                    
                    # Broadcast tick over event bus for WebSocket UI streams
                    await bus.publish("market_tick", {
                        "symbol": symbol,
                        "bid": bid,
                        "ask": ask,
                        "spread": spread,
                        "pct_change": self.pct_changes.get(symbol, 0.0),
                        "timestamp": datetime.utcnow().isoformat()
                    })
                    
                    # Check Candle Closes & Trigger Swarm Cycles
                    await self._check_and_trigger_cycles(symbol, bid, ask)

                await asyncio.sleep(2.0)
            except Exception as e:
                print(f"[Paper Feed] Error in main polling loop: {e}")
                await asyncio.sleep(5.0)

    async def _sync_live_price(self, symbol: str, ticker: str):
        clean_symbol = symbol.upper().replace(".ECN", "")
        async with httpx.AsyncClient() as client:
            try:
                if clean_symbol in ["XAUUSD", "GOLD", "BTCUSD", "ETHUSD", "SOLUSD"]:
                    binance_map = {
                        "XAUUSD": "PAXGUSDT",
                        "GOLD": "PAXGUSDT",
                        "BTCUSD": "BTCUSDT",
                        "ETHUSD": "ETHUSDT",
                        "SOLUSD": "SOLUSDT"
                    }
                    binance_symbol = binance_map.get(clean_symbol, "PAXGUSDT")
                    url = f"https://api.binance.com/api/v3/ticker/24hr?symbol={binance_symbol}"
                    res = await client.get(url, timeout=5.0)
                    if res.status_code == 200:
                        data = res.json()
                        price = float(data.get("lastPrice"))
                        pct_change = float(data.get("priceChangePercent"))
                        
                        self.current_prices[symbol] = round(price, 2 if "BTC" in clean_symbol or "ETH" in clean_symbol or "SOL" in clean_symbol or "XAU" in clean_symbol or "GOLD" in clean_symbol else 5)
                        self.pct_changes[symbol] = pct_change
                else:
                    # Forex - download timezone-safe 1-day bar via yfinance for exact Close and daily % change
                    def query_yf_forex():
                        t = yf.Ticker(ticker)
                        h = t.history(period="1d")
                        if not h.empty:
                            last_row = h.iloc[-1]
                            open_p = float(last_row["Open"])
                            close_p = float(last_row["Close"])
                            pct = ((close_p - open_p) / open_p) * 100.0
                            return close_p, pct
                        return None, None
                    
                    price, pct_change = await asyncio.to_thread(query_yf_forex)
                    if price is not None:
                        self.current_prices[symbol] = round(price, 5 if "JPY" not in clean_symbol else 2)
                        self.pct_changes[symbol] = pct_change
                    else:
                        # Fallback to completely open, unblocked ExchangeRate-API
                        url = "https://open.er-api.com/v6/latest/USD"
                        res = await client.get(url, timeout=5.0)
                        if res.status_code == 200:
                            data = res.json()
                            rates = data.get("rates", {})
                            if "EUR" in clean_symbol:
                                price = 1.0 / float(rates.get("EUR", 0.94))
                            elif "GBP" in clean_symbol:
                                price = 1.0 / float(rates.get("GBP", 0.79))
                            elif "JPY" in clean_symbol:
                                price = float(rates.get("JPY", 150.0))
                            self.current_prices[symbol] = round(price, 5 if "JPY" not in clean_symbol else 2)
                            self.pct_changes[symbol] = 0.05
            except Exception as e:
                # print(f"[Paper Feed] Live sync error for {symbol}: {e}")
                pass

    async def _check_and_trigger_cycles(self, symbol: str, current_bid: float, current_ask: float):
        now = datetime.utcnow()
        fast_mode = settings.paper_feed_fast_mode
        interval_seconds = settings.paper_feed_cycle_interval_seconds
        
        trigger_cycle = False
        key = f"{symbol}_M15"
        last_time = self.last_candle_time.get(key, now)
        
        if fast_mode:
            # Accelerated mode: trigger cycle on elapsed timer
            time_since = (now - last_time).total_seconds()
            if time_since >= interval_seconds:
                trigger_cycle = True
                self.last_candle_time[key] = now
        else:
            # Strict mode: trigger cycle on actual 15-minute clock boundaries (00, 15, 30, 45)
            if now.minute % 15 == 0 and now.second < 3:
                # Check if we already processed this minute to avoid multiple hits
                if last_time.minute != now.minute or (now - last_time).total_seconds() > 60:
                    trigger_cycle = True
                    self.last_candle_time[key] = now

        if trigger_cycle:
            print(f"[Paper Feed] [New M15 Candle Boundary Detected for {symbol}]")
            ticks = self.accumulated_ticks.get(symbol, [current_bid])
            self.accumulated_ticks[symbol] = []
            
            c = Candle(
                timestamp=now,
                open=float(ticks[0]),
                high=float(max(ticks)),
                low=float(min(ticks)),
                close=float(current_bid),
                volume=float(len(ticks) * 10.0)
            )
            self.orchestrator.state_manager.add_candle(symbol, "M15", c)
            
            # Trigger full parallel specialist agent consensus pipeline!
            print(f"[Paper Feed] Triggering Autonomous Swarm Consensus on live {symbol} bar close...")
            await self.orchestrator.run_cycle(symbol, current_bid, current_ask)
