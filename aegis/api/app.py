import asyncio
import os
from typing import List
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, FileResponse

from aegis.config import settings
from aegis.api.routes import router as api_router, get_orchestrator
from aegis.core.bus import bus
from aegis.db.session import init_db

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Autonomous Multi-Agent Trading Ecosystem",
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register API Router
app.include_router(api_router, prefix="/api/v1")


# WebSocket connection manager
class WebSocketManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)

    async def broadcast(self, message: dict):
        disconnected = []
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except Exception:
                disconnected.append(connection)
        for dead_conn in disconnected:
            self.disconnect(dead_conn)


_paper_feed_engine = None

def get_paper_feed_engine(orch=None):
    global _paper_feed_engine
    if _paper_feed_engine is None:
        if orch is None:
            orch = get_orchestrator()
        from aegis.data.paper_feed import PaperFeedEngine
        _paper_feed_engine = PaperFeedEngine(orchestrator=orch, symbols=["XAUUSD", "BTCUSD", "ETHUSD", "EURUSD"])
    return _paper_feed_engine


ws_manager = WebSocketManager()


@app.on_event("startup")
async def on_startup():
    await init_db()
    orch = get_orchestrator()
    
    # Restore prior session state (open trades, ledger balance, metrics) from the database
    try:
        from aegis.db.persistence import load_orchestrator_state
        await load_orchestrator_state(orch)
    except Exception as ex_load:
        print(f"[Startup] Warning: Failed to load previous session state: {ex_load}")

    eq = await orch.bridge.get_account_equity()
    orch.risk_governor.sync_equity(eq)

    # Automatically start MT5 live feed if DEFAULT_BROKER=mt5
    if settings.default_broker == "mt5":
        try:
            from aegis.api.routes import get_mt5_feed_engine
            feed = get_mt5_feed_engine(orch)
            await feed.start()
            print("[Startup] MetaTrader 5 Live Feed started automatically.")
        except Exception as e:
            print(f"[Startup] Failed to start MT5 Feed automatically: {e}")

    # Automatically start Paper simulated feed if DEFAULT_BROKER=paper
    if settings.default_broker == "paper":
        try:
            feed = get_paper_feed_engine(orch)
            await feed.start()
            print("[Startup] Autonomous Paper Trading Live Feed started automatically.")
        except Exception as e:
            print(f"[Startup] Failed to start Paper Feed automatically: {e}")

    # Start Economic Feed Engine
    try:
        from aegis.data.economic_feed import EconomicFeedEngine
        economic_feed = EconomicFeedEngine(orchestrator=orch)
        await economic_feed.start()
    except Exception as e:
        print(f"[Startup] Failed to start Economic Feed: {e}")
        
    # Start Alpha Vantage Feed Engine
    try:
        from aegis.data.alpha_vantage_feed import AlphaVantageFeedEngine
        av_feed = AlphaVantageFeedEngine(orchestrator=orch)
        await av_feed.start()
    except Exception as e:
        print(f"[Startup] Failed to start Alpha Vantage Feed: {e}")

    # Subscribe to Event Bus to forward real-time events to WebSockets
    async def forward_cycle(event_data):
        await ws_manager.broadcast({"type": "CYCLE_COMPLETED", "data": event_data})

    async def forward_trade(event_data):
        await ws_manager.broadcast({"type": "TRADE_LIFECYCLE_EVENT", "data": event_data})

    async def forward_alert(event_data):
        await ws_manager.broadcast({"type": "TRADE_ALERT", "data": event_data})

    async def forward_tick(tick_data):
        await ws_manager.broadcast({"type": "MARKET_TICK", "data": tick_data})

    async def forward_fundamentals(event_data):
        await ws_manager.broadcast({"type": "FUNDAMENTALS_UPDATED", "data": event_data})

    bus.subscribe("cycle_completed", forward_cycle)
    bus.subscribe("trade_lifecycle_event", forward_trade)
    bus.subscribe("trade_alert", forward_alert)
    bus.subscribe("market_tick", forward_tick)
    bus.subscribe("fundamentals_updated", forward_fundamentals)


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await ws_manager.connect(websocket)
    try:
        orch = get_orchestrator()
        equity = await orch.bridge.get_account_equity()
        open_positions = await orch.bridge.get_open_positions()
        records = orch.ledger.get_all_records()

        latest_bid = 0.0
        latest_ask = 0.0
        margin_free = equity
        try:
            from aegis.api.routes import get_mt5_feed_engine, MT5_AVAILABLE
            feed = get_mt5_feed_engine(orch)
            if feed and feed.latest_ticks:
                for s in ["XAUUSD.ecn", "XAUUSD", "GOLD"]:
                    if s in feed.latest_ticks:
                        latest_bid = float(feed.latest_ticks[s].get("bid", 0.0))
                        latest_ask = float(feed.latest_ticks[s].get("ask", 0.0))
                        break
            if latest_bid == 0.0:
                import MetaTrader5 as mt5
                for s in ["XAUUSD.ecn", "XAUUSD", "GOLD"]:
                    t = mt5.symbol_info_tick(s)
                    if t:
                        latest_bid = float(t.bid)
                        latest_ask = float(t.ask)
                        break
            if MT5_AVAILABLE:
                import MetaTrader5 as mt5
                acc = mt5.account_info()
                if acc:
                    margin_free = float(acc.margin_free)
        except Exception:
            pass

        # Send initial state snapshot with clean JSON-compatible serialization
        await websocket.send_json({
            "type": "INITIAL_STATE",
            "data": {
                "equity": equity,
                "margin_free": margin_free,
                "day_start_equity": orch.risk_governor.day_start_equity,
                "peak_equity": orch.risk_governor.peak_equity,
                "bid": latest_bid,
                "price": latest_bid,
                "ask": latest_ask,
                "last_execution_error": getattr(orch, "last_execution_error", None),
                "status": {
                    "broker_type": getattr(orch.bridge, "get_broker_display_name", lambda: "MT5")(),
                    "llm_provider": orch.llm_client.provider,
                    "safe_mode": orch.risk_governor.is_safe_mode,
                    "active_agents_count": sum(1 for r in records.values() if r.status == "ACTIVE"),
                    "total_agents_count": len(records),
                    "bid": latest_bid,
                    "price": latest_bid,
                    "ask": latest_ask,
                    "last_execution_error": getattr(orch, "last_execution_error", None),
                },
                "open_positions": [p.model_dump(mode="json") for p in open_positions],
                "pending_tickets": [t.model_dump(mode="json") for t in orch.pending_tickets.values()],
                "fundamentals": {
                    "events": [e.model_dump(mode="json") for e in orch.state_manager.upcoming_events],
                    "news": [n.model_dump(mode="json") for n in orch.state_manager.news_articles],
                    "macro": [m.model_dump(mode="json") for m in orch.state_manager.macro_indicators],
                },
                "agents": {aid: rec.model_dump(mode="json") for aid, rec in records.items()},
                "recent_cycles": [c.model_dump(mode="json") for c in orch.cycle_history[-10:]],
            },
        })

        while True:
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)
    except Exception as e:
        ws_manager.disconnect(websocket)


# Mount dashboard html
dashboard_file = os.path.join(os.path.dirname(os.path.dirname(__file__)), "dashboard", "index.html")


@app.get("/", response_class=HTMLResponse)
async def serve_dashboard():
    if os.path.exists(dashboard_file):
        with open(dashboard_file, "r", encoding="utf-8") as f:
            return HTMLResponse(content=f.read())
    return HTMLResponse(content="<h1>AEGIS Multi-Agent Trading Engine Running</h1>")
