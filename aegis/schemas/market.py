from typing import List, Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field


class Candle(BaseModel):
    timestamp: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float


class TechnicalIndicators(BaseModel):
    ema_20: Optional[float] = None
    ema_50: Optional[float] = None
    ema_200: Optional[float] = None
    rsi_14: Optional[float] = None
    atr_14: Optional[float] = None
    swing_high: Optional[float] = None
    swing_low: Optional[float] = None
    vwap: Optional[float] = None
    liquidity_sweep_detected: bool = False
    sweep_direction: Optional[str] = None # BULLISH_SWEEP, BEARISH_SWEEP


class EconomicEvent(BaseModel):
    event_id: str
    name: str
    currency: str
    impact: str # LOW, MEDIUM, HIGH, TIER_1
    scheduled_time: datetime
    actual: Optional[float] = None
    forecast: Optional[float] = None
    previous: Optional[float] = None
    minutes_until_event: float
    unit: Optional[str] = None
    multiplier: Optional[str] = None


class MacroIndicator(BaseModel):
    name: str
    value: float
    timestamp: datetime

class NewsArticle(BaseModel):
    title: str
    url: str
    summary: str
    sentiment_score: float
    sentiment_label: str # BULLISH, BEARISH, NEUTRAL

class SessionInfo(BaseModel):
    session_name: str # ASIA, LONDON, NEW_YORK, LONDON_NY_OVERLAP, CLOSED
    is_active: bool = True
    session_liquidity: str = "NORMAL" # LOW, NORMAL, HIGH


class OrderBookDepth(BaseModel):
    bid_depth: float = 0.0
    ask_depth: float = 0.0
    spread: float = 0.0
    rolling_median_spread: float = 0.0
    spread_ratio: float = 1.0


class MarketSnapshot(BaseModel):
    snapshot_id: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    symbol: str
    current_bid: float
    current_ask: float
    spread: float
    rolling_median_spread: float
    spread_ratio: float
    candles_m5: List[Candle] = Field(default_factory=list)
    candles_m15: List[Candle] = Field(default_factory=list)
    candles_h1: List[Candle] = Field(default_factory=list)
    candles_h4: List[Candle] = Field(default_factory=list)
    candles_d1: List[Candle] = Field(default_factory=list)
    indicators_m15: TechnicalIndicators = Field(default_factory=TechnicalIndicators)
    indicators_h1: TechnicalIndicators = Field(default_factory=TechnicalIndicators)
    upcoming_events: List[EconomicEvent] = Field(default_factory=list)
    news_sentiment: List[NewsArticle] = Field(default_factory=list)
    macro_indicators: List[MacroIndicator] = Field(default_factory=list)
    session: SessionInfo = Field(default_factory=lambda: SessionInfo(session_name="NEW_YORK", is_active=True))
    order_book: Optional[OrderBookDepth] = None
    open_positions_count: int = 0
    current_equity: float = 100000.0
    current_daily_drawdown_pct: float = 0.0
    current_total_drawdown_pct: float = 0.0
    metadata: Dict[str, Any] = Field(default_factory=dict)
