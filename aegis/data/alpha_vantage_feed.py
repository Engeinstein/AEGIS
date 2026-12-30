import asyncio
import httpx
from datetime import datetime
from typing import List, Optional

from aegis.config import settings
from aegis.schemas.market import NewsArticle, MacroIndicator
from aegis.core.orchestrator import AegisOrchestrator
from aegis.core.bus import bus

class AlphaVantageFeedEngine:
    def __init__(self, orchestrator: AegisOrchestrator, update_interval_minutes: int = 60):
        self.orchestrator = orchestrator
        self.update_interval = update_interval_minutes * 60
        self.is_running = False
        self._task: Optional[asyncio.Task] = None
        self.api_key = settings.alpha_vantage_api_key
        self.base_url = "https://www.alphavantage.co/query"
        self.topics = "economy_macro,finance"

    async def start(self):
        if self.is_running:
            return
        if not self.api_key:
            print("[Alpha Vantage Feed] No API key provided. Feed will use mock data or skip.")
            
        self.is_running = True
        self._task = asyncio.create_task(self._poll_loop())
        print("[Alpha Vantage Feed] Engine started.")

    async def stop(self):
        self.is_running = False
        if self._task:
            self._task.cancel()
            self._task = None
        print("[Alpha Vantage Feed] Engine stopped.")

    async def _poll_loop(self):
        while self.is_running:
            try:
                # Fetch News
                news = await self.fetch_news_sentiment()
                self.orchestrator.state_manager.set_news(news)

                # Fetch Macro (10Y Treasury & CPI)
                # Keep rate limit in mind (free tier is 25 per day, so we must be extremely careful or use sparingly)
                indicators = []
                yield_data = await self.fetch_macro_indicator("TREASURY_YIELD", "US_10Y_TREASURY")
                if yield_data: indicators.append(yield_data)
                
                cpi_data = await self.fetch_macro_indicator("CPI", "US_CPI")
                if cpi_data: indicators.append(cpi_data)

                if indicators:
                    self.orchestrator.state_manager.set_macro_indicators(indicators)
                
                print(f"[Alpha Vantage Feed] Updated {len(news)} news articles and {len(indicators)} macro indicators.")
                
                # Publish to event bus for real-time WebSocket broadcast
                await bus.publish("fundamentals_updated", {
                    "news": [n.model_dump(mode="json") for n in news],
                    "macro": [m.model_dump(mode="json") for m in indicators],
                    "events": [e.model_dump(mode="json") for e in self.orchestrator.state_manager.upcoming_events]
                })
            except Exception as e:
                print(f"[Alpha Vantage Feed] Error in polling loop: {e}")

            # Sleep for interval (e.g. 1 hour)
            await asyncio.sleep(self.update_interval)

    async def fetch_news_sentiment(self) -> List[NewsArticle]:
        if not self.api_key:
            print("[Alpha Vantage Feed] No API key. Falling back to Google News RSS feed.")
            return await self.fetch_google_news_rss()
            
        params = {
            "function": "NEWS_SENTIMENT",
            "topics": self.topics,
            "sort": "LATEST",
            "limit": "10",
            "apikey": self.api_key
        }
        async with httpx.AsyncClient() as client:
            try:
                response = await client.get(self.base_url, params=params, timeout=10.0)
                response.raise_for_status()
                data = response.json()
                
                if "Information" in data and "rate limit" in data["Information"].lower():
                    print("[Alpha Vantage Feed] API rate limit hit for News. Falling back to Google News RSS feed.")
                    return await self.fetch_google_news_rss()
                    
                articles = data.get("feed", [])
                if not articles:
                    print("[Alpha Vantage Feed] Empty feed returned. Falling back to Google News RSS feed.")
                    return await self.fetch_google_news_rss()

                parsed_news = []
                for item in articles[:10]:
                    score = float(item.get("overall_sentiment_score", 0.0))
                    label = item.get("overall_sentiment_label", "Neutral").upper()
                    
                    parsed_news.append(NewsArticle(
                        title=item.get("title", ""),
                        url=item.get("url", ""),
                        summary=item.get("summary", ""),
                        sentiment_score=score,
                        sentiment_label=label
                    ))
                return parsed_news
            except Exception as e:
                print(f"[Alpha Vantage Feed] News fetch failed: {e}. Falling back to Google News RSS feed.")
                return await self.fetch_google_news_rss()

    async def fetch_google_news_rss(self) -> List[NewsArticle]:
        url = 'https://news.google.com/rss/search?q=forex+OR+crypto+OR+inflation+OR+"central+bank"&hl=en-US&gl=US&ceid=US:en'
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/115.0.0.0 Safari/537.36"
        }
        async with httpx.AsyncClient(headers=headers) as client:
            try:
                response = await client.get(url, timeout=10.0)
                response.raise_for_status()
                xml_data = response.text
                
                import xml.etree.ElementTree as ET
                import re
                
                root = ET.fromstring(xml_data)
                parsed_news = []
                items = root.findall(".//item")
                
                for item in items[:10]:
                    title = item.find("title").text if item.find("title") is not None else ""
                    link = item.find("link").text if item.find("link") is not None else ""
                    description = item.find("description").text if item.find("description") is not None else ""
                    
                    # Clean description from HTML if any
                    clean_desc = re.sub('<[^<]+?>', '', description)
                    if not clean_desc:
                        clean_desc = "Live market commentary and news reports concerning the global economy and financial indicators."
                    
                    # Calculate keyword-based sentiment
                    title_lower = title.lower() + " " + clean_desc.lower()
                    
                    bull_words = ["surge", "gain", "higher", "rise", "grow", "bullish", "jump", "rally", "boost", "positive", "strong", "easing", "rate cut", "easing policy"]
                    bear_words = ["drop", "fall", "lower", "bearish", "slump", "plunge", "tumble", "decline", "weak", "cut", "inflation rises", "hike", "rate hike", "deficit", "recession", "concern"]
                    
                    bull_count = sum(1 for w in bull_words if w in title_lower)
                    bear_count = sum(1 for w in bear_words if w in title_lower)
                    
                    if bull_count > bear_count:
                        label = "BULLISH"
                        score = min(0.1 + 0.15 * (bull_count - bear_count), 0.95)
                    elif bear_count > bull_count:
                        label = "BEARISH"
                        score = max(-0.1 - 0.15 * (bear_count - bull_count), -0.95)
                    else:
                        label = "NEUTRAL"
                        score = 0.0
                        
                    parsed_news.append(NewsArticle(
                        title=title,
                        url=link,
                        summary=clean_desc,
                        sentiment_score=score,
                        sentiment_label=label
                    ))
                return parsed_news
            except Exception as e:
                print(f"[Alpha Vantage Feed] Google News RSS fetch failed: {e}")
                return []

    async def fetch_macro_indicator(self, function_name: str, name_label: str) -> Optional[MacroIndicator]:
        if not self.api_key:
            return self.fetch_macro_indicator_fallback(function_name, name_label)
            
        params = {
            "function": function_name,
            "apikey": self.api_key
        }
        if function_name == "TREASURY_YIELD":
            params["maturity"] = "10year"
        if function_name == "CPI":
            params["interval"] = "monthly"

        async with httpx.AsyncClient() as client:
            try:
                response = await client.get(self.base_url, params=params, timeout=10.0)
                response.raise_for_status()
                data = response.json()
                
                if "Information" in data and "rate limit" in data["Information"].lower():
                    print(f"[Alpha Vantage Feed] API rate limit hit for {function_name}. Using fallback.")
                    return self.fetch_macro_indicator_fallback(function_name, name_label)
                    
                series = data.get("data", [])
                if series:
                    latest = series[0]
                    try:
                        val = float(latest.get("value", 0.0))
                    except Exception:
                        val = 0.0
                    return MacroIndicator(
                        name=name_label,
                        value=val,
                        timestamp=datetime.strptime(latest.get("date"), "%Y-%m-%d")
                    )
            except Exception as e:
                print(f"[Alpha Vantage Feed] {function_name} fetch failed: {e}. Using fallback.")
                return self.fetch_macro_indicator_fallback(function_name, name_label)
        return self.fetch_macro_indicator_fallback(function_name, name_label)

    def fetch_macro_indicator_fallback(self, function_name: str, name_label: str) -> MacroIndicator:
        # Defaults
        val = 4.28 if function_name == "TREASURY_YIELD" else 3.3
        dt = datetime.utcnow()
        
        # Try to extract from state_manager's economic events
        events = getattr(self.orchestrator.state_manager, "upcoming_events", []) if self.orchestrator else []
        for e in events:
            if function_name == "CPI" and ("PCE" in e.name or "CPI" in e.name) and e.currency == "USD":
                candidate = e.previous or e.forecast or e.actual
                if candidate is not None:
                    val = candidate
                    dt = e.scheduled_time
                    break
            elif function_name == "TREASURY_YIELD" and "Treasury" in e.name and e.currency == "USD":
                candidate = e.previous or e.forecast or e.actual
                if candidate is not None:
                    val = candidate
                    dt = e.scheduled_time
                    break
                    
        return MacroIndicator(
            name=name_label,
            value=val,
            timestamp=dt
        )
