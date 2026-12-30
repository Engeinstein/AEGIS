from typing import List, Dict, Optional, Any
from datetime import datetime
import numpy as np
import pandas as pd
from aegis.schemas.market import (
    MarketSnapshot,
    Candle,
    TechnicalIndicators,
    EconomicEvent,
    MacroIndicator,
    NewsArticle,
    SessionInfo,
    OrderBookDepth,
)


class StateManager:
    def __init__(self):
        self.candles_m5: Dict[str, List[Candle]] = {}
        self.candles_m15: Dict[str, List[Candle]] = {}
        self.candles_h1: Dict[str, List[Candle]] = {}
        self.candles_h4: Dict[str, List[Candle]] = {}
        self.candles_d1: Dict[str, List[Candle]] = {}
        self.spread_history: Dict[str, List[float]] = {}
        self.upcoming_events: List[EconomicEvent] = []
        self.news_articles: List[NewsArticle] = []
        self.macro_indicators: List[MacroIndicator] = []

    def update_spread(self, symbol: str, spread: float):
        if symbol not in self.spread_history:
            self.spread_history[symbol] = []
        self.spread_history[symbol].append(spread)
        if len(self.spread_history[symbol]) > 100:
            self.spread_history[symbol].pop(0)

    def get_rolling_median_spread(self, symbol: str) -> float:
        history = self.spread_history.get(symbol, [])
        if not history:
            return 0.3
        return float(np.median(history))

    def add_candle(self, symbol: str, timeframe: str, candle: Candle):
        buffer_map = {
            "M5": self.candles_m5,
            "M15": self.candles_m15,
            "H1": self.candles_h1,
            "H4": self.candles_h4,
            "D1": self.candles_d1,
        }
        target_buf = buffer_map.get(timeframe.upper())
        if target_buf is not None:
            if symbol not in target_buf:
                target_buf[symbol] = []
            target_buf[symbol].append(candle)
            if len(target_buf[symbol]) > 300:
                target_buf[symbol].pop(0)

    def set_events(self, events: List[EconomicEvent]):
        self.upcoming_events = events

    def set_news(self, news: List[NewsArticle]):
        self.news_articles = news

    def set_macro_indicators(self, indicators: List[MacroIndicator]):
        self.macro_indicators = indicators

    def compute_indicators(self, candles: List[Candle]) -> TechnicalIndicators:
        if len(candles) < 14:
            return TechnicalIndicators()

        closes = np.array([c.close for c in candles])
        highs = np.array([c.high for c in candles])
        lows = np.array([c.low for c in candles])

        ema_20 = float(pd.Series(closes).ewm(span=20, adjust=False).mean().iloc[-1]) if len(closes) >= 20 else None
        ema_50 = float(pd.Series(closes).ewm(span=50, adjust=False).mean().iloc[-1]) if len(closes) >= 50 else None
        ema_200 = float(pd.Series(closes).ewm(span=200, adjust=False).mean().iloc[-1]) if len(closes) >= 200 else None

        delta = pd.Series(closes).diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / (loss + 1e-9)
        rsi_14 = float((100 - (100 / (1 + rs))).iloc[-1]) if len(closes) >= 15 else 50.0

        tr1 = highs[1:] - lows[1:]
        tr2 = np.abs(highs[1:] - closes[:-1])
        tr3 = np.abs(lows[1:] - closes[:-1])
        tr = np.maximum(tr1, np.maximum(tr2, tr3))
        atr_14 = float(pd.Series(tr).rolling(14).mean().iloc[-1]) if len(tr) >= 14 else 1.5

        swing_high = float(np.max(highs[-20:])) if len(highs) >= 20 else float(np.max(highs))
        swing_low = float(np.min(lows[-20:])) if len(lows) >= 20 else float(np.min(lows))

        recent_low = lows[-1]
        prev_low = float(np.min(lows[-10:-1])) if len(lows) >= 10 else recent_low
        bullish_sweep = (recent_low < prev_low) and (closes[-1] > prev_low)

        recent_high = highs[-1]
        prev_high = float(np.max(highs[-10:-1])) if len(highs) >= 10 else recent_high
        bearish_sweep = (recent_high > prev_high) and (closes[-1] < prev_high)

        sweep_detected = bullish_sweep or bearish_sweep
        sweep_dir = "BULLISH_SWEEP" if bullish_sweep else ("BEARISH_SWEEP" if bearish_sweep else None)

        return TechnicalIndicators(
            ema_20=ema_20,
            ema_50=ema_50,
            ema_200=ema_200,
            rsi_14=round(rsi_14, 2),
            atr_14=round(atr_14, 2),
            swing_high=round(swing_high, 2),
            swing_low=round(swing_low, 2),
            liquidity_sweep_detected=sweep_detected,
            sweep_direction=sweep_dir,
        )

    def freeze_snapshot(
        self,
        symbol: str,
        current_bid: float,
        current_ask: float,
        equity: float = 100000.0,
        daily_dd: float = 0.0,
        total_dd: float = 0.0,
        open_pos_count: int = 0,
    ) -> MarketSnapshot:
        spread = round(current_ask - current_bid, 3)
        self.update_spread(symbol, spread)
        med_spread = self.get_rolling_median_spread(symbol)
        spread_ratio = round(spread / med_spread, 2) if med_spread > 0 else 1.0

        candles_m15 = self.candles_m15.get(symbol, [])
        candles_h1 = self.candles_h1.get(symbol, [])

        ind_m15 = self.compute_indicators(candles_m15)
        ind_h1 = self.compute_indicators(candles_h1)

        utc_hour = datetime.utcnow().hour
        if 0 <= utc_hour < 7:
            s_name = "ASIA"
        elif 7 <= utc_hour < 12:
            s_name = "LONDON"
        elif 12 <= utc_hour < 16:
            s_name = "LONDON_NY_OVERLAP"
        elif 16 <= utc_hour < 21:
            s_name = "NEW_YORK"
        else:
            s_name = "ASIA"

        snapshot_id = f"snap_{symbol}_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}"

        return MarketSnapshot(
            snapshot_id=snapshot_id,
            timestamp=datetime.utcnow(),
            symbol=symbol,
            current_bid=current_bid,
            current_ask=current_ask,
            spread=spread,
            rolling_median_spread=med_spread,
            spread_ratio=spread_ratio,
            candles_m5=self.candles_m5.get(symbol, [])[-50:],
            candles_m15=candles_m15[-50:],
            candles_h1=candles_h1[-50:],
            candles_h4=self.candles_h4.get(symbol, [])[-50:],
            candles_d1=self.candles_d1.get(symbol, [])[-50:],
            indicators_m15=ind_m15,
            indicators_h1=ind_h1,
            upcoming_events=self.upcoming_events,
            news_sentiment=self.news_articles,
            macro_indicators=self.macro_indicators,
            session=SessionInfo(session_name=s_name, is_active=True),
            open_positions_count=open_pos_count,
            current_equity=equity,
            current_daily_drawdown_pct=daily_dd,
            current_total_drawdown_pct=total_dd,
        )
