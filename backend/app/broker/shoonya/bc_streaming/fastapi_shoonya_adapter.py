import asyncio
import json
import logging
import os
import time
import uuid
from typing import Any, Dict, List, Optional, Tuple, Set

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from pydantic import BaseModel


# Mocking external dependencies for the sake of the conversion example
class Config:
    MODE_LTP = 1
    MODE_QUOTE = 2
    MODE_DEPTH = 3
    MAX_RECONNECT_ATTEMPTS = 5
    BASE_RECONNECT_DELAY = 1.0
    MAX_RECONNECT_DELAY = 60.0
    MSG_AUTH = "at"
    MSG_TOUCHLINE_FULL = "tf"
    MSG_TOUCHLINE_PARTIAL = "tp"
    MSG_DEPTH_FULL = "df"
    MSG_DEPTH_PARTIAL = "dp"


class MarketDataCache:
    def __init__(self):
        self.cache = {}

    def update(self, token, data):
        if token not in self.cache:
            self.cache[token] = {}
        self.cache[token].update(data)
        return self.cache[token]

    def clear(self, token=None):
        if token:
            self.cache.pop(token, None)
        else:
            self.cache.clear()

    def get_stats(self):
        return {"size": len(self.cache)}


class Normalizer:
    def normalize(self, data, msg_type):
        return data


class ShoonyaWebSocket:
    def __init__(self, **kwargs):
        self.on_open = kwargs.get("on_open")
        self.on_message = kwargs.get("on_message")
        self.on_error = kwargs.get("on_error")
        self.on_close = kwargs.get("on_close")

    async def connect(self):
        return True

    def stop(self):
        pass

    def subscribe_touchline(self, scrip):
        pass

    def subscribe_depth(self, scrip):
        pass

    def unsubscribe_touchline(self, scrip):
        pass

    def unsubscribe_depth(self, scrip):
        pass


class ShoonyaWebSocketAdapter:
    """Shoonya WebSocket adapter converted to FastAPI/Asyncio"""

    def __init__(self):
        self.logger = logging.getLogger("shoonya_websocket")
        self._setup_adapter()
        self._setup_market_cache()
        self._setup_connection_management()
        self._setup_normalizers()

    def _setup_adapter(self):
        self.user_id = None
        self.broker_name = "shoonya"
        self.ws_client = None
        self.actid = None
        self.susertoken = None

    def _setup_market_cache(self):
        self.market_cache = MarketDataCache()
        self.subscriptions = {}
        self.token_to_symbol = {}
        self.ws_subscription_refs = {}

    def _setup_connection_management(self):
        self.running = False
        self.connected = False
        self.lock = asyncio.Lock()
        self.reconnect_attempts = 0
        self.reconnect_task = None

    def _setup_normalizers(self):
        self.normalizers = {
            Config.MODE_LTP: Normalizer(),
            Config.MODE_QUOTE: Normalizer(),
            Config.MODE_DEPTH: Normalizer(),
        }

    async def initialize(
        self, 
        broker_name: str, 
        user_id: str, 
        auth_data: Optional[Dict[str, str]] = None
    ) -> None:
        self.user_id = user_id
        self.broker_name = broker_name

        # In a real app, these would come from env or DB
        self.actid = os.getenv("BROKER_API_KEY", user_id)
        self.susertoken = "mock_token"  # get_auth_token(user_id)

        self.ws_client = ShoonyaWebSocket(
            user_id=self.actid,
            actid=self.actid,
            susertoken=self.susertoken,
            on_message=self._on_message,
            on_error=self._on_error,
            on_close=self._on_close,
            on_open=self._on_open,
        )
        self.running = True

    async def connect(self) -> None:
        if not self.ws_client:
            raise ValueError("WebSocket client not initialized")

        self.logger.info("Connecting to Shoonya WebSocket...")
        connected = await self.ws_client.connect()

        if connected:
            self.connected = True
            self.reconnect_attempts = 0
            self.logger.info("Connected successfully")
            await self._on_open(None)
        else:
            raise ConnectionError("Failed to connect")

    async def disconnect(self) -> None:
        self.running = False
        if self.reconnect_task:
            self.reconnect_task.cancel()

        async with self.lock:
            self.subscriptions.clear()
            self.token_to_symbol.clear()
            self.ws_subscription_refs.clear()

        if self.ws_client:
            self.ws_client.stop()
            self.ws_client = None

        self.market_cache.clear()
        self.connected = False
        self.logger.info("Disconnected and cleaned up")

    async def subscribe(
        self,
        symbol: str,
        exchange: str,
        mode: int = Config.MODE_QUOTE,
        depth_level: int = 5,
    ) -> Dict[str, Any]:
        try:
            # Mock token info lookup
            token = f"token_{symbol}"
            brexchange = exchange
            scrip = f"{exchange}|{token}"

            subscription = {
                "symbol": symbol,
                "exchange": exchange,
                "mode": mode,
                "depth_level": depth_level,
                "token": token,
                "scrip": scrip,
            }

            correlation_id = f"{symbol}_{exchange}_{mode}_{uuid.uuid4().hex[:8]}"
            base_correlation_id = f"{symbol}_{exchange}_{mode}"

            async with self.lock:
                already_ws_subscribed = any(
                    cid.startswith(base_correlation_id)
                    for cid in self.subscriptions.keys()
                )

                self.subscriptions[correlation_id] = subscription
                self.token_to_symbol[token] = (symbol, exchange)

                if self.connected and not already_ws_subscribed:
                    self._websocket_subscribe(subscription)

            return {
                "status": "success",
                "message": f"Subscribed to {symbol}",
                "correlation_id": correlation_id,
            }
        except Exception as e:
            return {"status": "error", "message": str(e)}

    def _websocket_subscribe(self, subscription: dict) -> None:
        scrip = subscription["scrip"]
        mode = subscription["mode"]

        if scrip not in self.ws_subscription_refs:
            self.ws_subscription_refs[scrip] = {"touchline_count": 0, "depth_count": 0}

        if mode in [Config.MODE_LTP, Config.MODE_QUOTE]:
            if self.ws_subscription_refs[scrip]["touchline_count"] == 0:
                self.ws_client.subscribe_touchline(scrip)
            self.ws_subscription_refs[scrip]["touchline_count"] += 1
        elif mode == Config.MODE_DEPTH:
            if self.ws_subscription_refs[scrip]["depth_count"] == 0:
                self.ws_client.subscribe_depth(scrip)
            self.ws_subscription_refs[scrip]["depth_count"] += 1

    async def _on_open(self, ws):
        self.connected = True
        # Logic to resubscribe all...
        pass

    async def _on_message(self, ws, message):
        # Async message processing
        data = json.loads(message)
        # ... processing logic ...
        pass

    def _on_error(self, ws, error):
        self.logger.error(f"Error: {error}")
        if self.running:
            asyncio.create_task(self._schedule_reconnection())

    def _on_close(self, ws, code, msg):
        self.connected = False
        if self.running:
            asyncio.create_task(self._schedule_reconnection())

    async def _schedule_reconnection(self):
        if self.reconnect_attempts >= Config.MAX_RECONNECT_ATTEMPTS:
            return

        delay = min(
            Config.BASE_RECONNECT_DELAY * (2**self.reconnect_attempts),
            Config.MAX_RECONNECT_DELAY,
        )
        self.reconnect_attempts += 1
        await asyncio.sleep(delay)
        await self.connect()


# FastAPI App Integration
app = FastAPI()
adapter = ShoonyaWebSocketAdapter()


@app.on_event("startup")
async def startup_event():
    await adapter.initialize("shoonya", "user123")
    # asyncio.create_task(adapter.connect())


@app.post("/subscribe")
async def subscribe(symbol: str, exchange: str, mode: int = 2):
    return await adapter.subscribe(symbol, exchange, mode)


@app.websocket("/ws/marketdata")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            # In a real app, this would stream data from the adapter
            data = await websocket.receive_text()
            await websocket.send_json({"echo": data})
    except WebSocketDisconnect:
        pass
