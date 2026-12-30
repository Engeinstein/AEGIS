import asyncio
import httpx
from datetime import datetime
from typing import List, Optional
import dateutil.parser

from aegis.schemas.market import EconomicEvent
from aegis.core.orchestrator import AegisOrchestrator
from aegis.core.bus import bus

class EconomicFeedEngine:
    def __init__(self, orchestrator: AegisOrchestrator, update_interval_minutes: int = 60):
        self.orchestrator = orchestrator
        self.update_interval = update_interval_minutes * 60
        self.is_running = False
        self._task: Optional[asyncio.Task] = None
        self.source_url = "https://biquote.io/api/calendar?countries=US,EU,GB,CA,CH,JP,AU,NZ"

    async def start(self):
        if self.is_running:
            return
        self.is_running = True
        self._task = asyncio.create_task(self._poll_loop())
        print("[Economic Feed] Engine started.")

    async def stop(self):
        self.is_running = False
        if self._task:
            self._task.cancel()
            self._task = None
        print("[Economic Feed] Engine stopped.")

    async def _poll_loop(self):
        while self.is_running:
            try:
                events = await self.fetch_events()
                if events:
                    # Filter for future events or recent ones, and map them to our schema
                    # For simplicity, just set all events to StateManager
                    self.orchestrator.state_manager.set_events(events)
                    print(f"[Economic Feed] Updated {len(events)} events in StateManager.")
                    
                    # Publish to event bus for real-time WebSocket broadcast
                    await bus.publish("fundamentals_updated", {
                        "news": [n.model_dump(mode="json") for n in self.orchestrator.state_manager.news_articles],
                        "macro": [m.model_dump(mode="json") for m in self.orchestrator.state_manager.macro_indicators],
                        "events": [e.model_dump(mode="json") for e in events]
                    })
            except Exception as e:
                print(f"[Economic Feed] Error fetching data: {e}")
            
            # Wait for next update
            await asyncio.sleep(self.update_interval)

    async def fetch_events(self) -> List[EconomicEvent]:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/115.0.0.0 Safari/537.36",
            "Accept": "application/json"
        }
        async with httpx.AsyncClient(headers=headers) as client:
            try:
                response = await client.get(self.source_url, timeout=10.0)
                if response.status_code == 429:
                    print("[Economic Feed] API rate limit (429) hit. Will retry later.")
                    return []
                response.raise_for_status()
                data = response.json()
            except Exception as req_ex:
                print(f"[Economic Feed] Request failed: {req_ex}")
                return []
            
            parsed_events = []
            import dateutil.tz
            now = datetime.utcnow()
            for item in data:
                try:
                    # parse timezone aware date to utc naive datetime
                    event_time = dateutil.parser.parse(item["time"]).astimezone(dateutil.tz.tzutc()).replace(tzinfo=None)
                    
                    impact = item.get("importance", "low").upper()
                    if "HIGH" in impact:
                        impact = "HIGH"
                    elif "MEDIUM" in impact or "MED" in impact:
                        impact = "MEDIUM"
                    else:
                        impact = "LOW"
                    
                    # calculate minutes until event
                    delta = (event_time - now).total_seconds()
                    minutes_until = delta / 60.0
                    
                    # only keep upcoming events or recent past ones (-60 mins)
                    if minutes_until > -60:
                        # try to parse values as floats if possible
                        actual = None
                        if item.get("actual") is not None:
                            try:
                                actual = float(item["actual"])
                            except Exception:
                                pass
                                
                        forecast = None
                        if item.get("forecast") is not None:
                            try:
                                forecast = float(item["forecast"])
                            except Exception:
                                pass
                                
                        previous = None
                        if item.get("previous") is not None:
                            try:
                                previous = float(item["previous"])
                            except Exception:
                                pass

                        evt = EconomicEvent(
                            event_id=item.get("id", f"{item.get('countryCode')}_{item.get('name')}_{item.get('time')}").replace(" ", "_"),
                            name=item.get("name", "Unknown"),
                            currency=item.get("currency", "USD"),
                            impact=impact,
                            scheduled_time=event_time,
                            actual=actual, 
                            forecast=forecast,
                            previous=previous,
                            minutes_until_event=minutes_until,
                            unit=item.get("unit"),
                            multiplier=item.get("multiplier")
                        )
                        parsed_events.append(evt)
                except Exception as ex:
                    print(f"[Economic Feed] Failed to parse event {item}: {ex}")
                    continue
            
            # Sort by time
            parsed_events.sort(key=lambda x: x.scheduled_time)
            return parsed_events

