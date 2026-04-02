# app/broker/shoonya/streaming/shoonya_adapter.py
"""
Shoonya WebSocket Adapter - FastAPI Native Implementation
"""

import uuid
import json
import logging
import asyncio
from typing import Any, Dict, Optional

from app.broker.shoonya.config import Config
from app.broker.shoonya.helpers.market_normalizer import (
    LTPNormalizer,
    QuoteNormalizer,
    DepthNormalizer,
)
from app.broker.shoonya.helpers.market_data_cache import MarketDataCache
from app.websocket_proxy.base_adapter import BaseBrokerWebSocketAdapter
from app.crud.broker_credential_crud import get_authToken_by_broker_id
from app.broker.shoonya.streaming.shoonya_mapping import ShoonyaExchangeMapper
from app.broker.shoonya.streaming.shoonya_websocket import ShoonyaWebSocket

logger = logging.getLogger("shoonya_adapter")

class ShoonyaWebSocketAdapter(BaseBrokerWebSocketAdapter):
    """Shoonya WebSocket adapter converted to FastAPI/Asyncio"""

    def __init__(self):
        super().__init__()
        self.logger = logging.getLogger("shoonya_websocket")
        self.heartbeat_task = None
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
        self.subscriptions: dict[str, dict] = {}
        self.token_to_symbol: dict[str, tuple[str, str]] = {}
        self.ws_subscription_refs = {}

    def _setup_connection_management(self):
        self.running = False
        self.connected = False
        self.lock = asyncio.Lock()
        self.reconnect_attempts = 0
        self.reconnect_task = None

    def _setup_normalizers(self):
        self.normalizers = {
            Config.MODE_LTP: LTPNormalizer(),
            Config.MODE_QUOTE: QuoteNormalizer(),
            Config.MODE_DEPTH: DepthNormalizer(),
        }

    async def initialize(
        self, broker_name: str, user_id: str, auth_data: Optional[Dict[str, str]] = None
    ) -> None:
        self.user_id = user_id
        self.broker_name = broker_name

        # In a real app, these would come from env or DB
        self.actid = user_id
        self.susertoken = get_authToken_by_broker_id(user_id)

        if not self.actid or not self.susertoken:
            self.logger.error(f"Missing Shoonya credentials for user {user_id}")
            raise ValueError(f"Missing Shoonya credentials for user {user_id}")

        self.logger.info(f"Using Shoonya credentials - User ID: {self.actid}")

        # Initialize WebSocket client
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

            # Start heartbeat loop in background
            if self.heartbeat_task and not self.heartbeat_task.done():
                self.heartbeat_task.cancel()

            self.heartbeat_task = asyncio.create_task(self._send_heartbeat())

            await self._on_open(None)
        else:
            raise ConnectionError("Failed to connect")

    async def disconnect(self) -> None:
        self.running = False

        if self.heartbeat_task:
            self.heartbeat_task.cancel()
            self.heartbeat_task = None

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

    async def unsubscribe(self, symbols):
        self.subscriptions = [s for s in self.subscriptions if s not in symbols]
        logger.info("Shoonya adapter unsubscribed from symbols: %s", symbols)

    async def get_quote(self, symbol: str, exchange: str) -> dict:
        # Minimal stub for now
        return {"symbol": symbol, "exchange": exchange, "ltp": None}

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
        async with self.lock:
            for sub in self.subscriptions.values():
                self._websocket_subscribe(sub)
        self.logger.info("Resubscribed all symbols after reconnect")

    async def _on_message(self, ws, message):
        """Handle incoming market data messages"""
        self.logger.debug(f"[RAW_MESSAGE] {message}")

        try:
            data = json.loads(message)
            msg_type = data.get("t")

            if msg_type == Config.AUTH:
                self.logger.info(f"Authentication response: {data}")
                await self._on_open(ws)
                return

            if msg_type in (
                Config.TOUCHLINE_FULL,
                Config.TOUCHLINE_PARTIAL,
                Config.DEPTH_FULL,
                Config.DEPTH_PARTIAL,
            ):
                await self._process_market_message(data)
            else:
                self.logger.debug(f"Unknown message type {msg_type}: {data}")

        except json.JSONDecodeError as e:
            self.logger.error(f"JSON decode error: {e}, message: {message}")
        except Exception as e:
            self.logger.error(f"Message processing error: {e}", exc_info=True)

    async def _process_market_message(self, data: dict[str, Any]) -> None:
        """Process market data messages with normalization and publishing"""
        try:
            msg_type = data.get("t")
            token = data.get("tk")

            # Validate message
            if not self._is_valid_market_message(msg_type, token):
                return

            symbol, exchange = self._get_symbol_info(token)
            if not symbol:
                return

            # Find subscriptions tied to this token
            matching_subscriptions = self._find_matching_subscriptions(token)

            for subscription in matching_subscriptions:
                if self._should_process_message(msg_type, subscription["mode"]):
                    mode = subscription["mode"]

                    # Dispatch to correct normalizer
                    if mode == Config.MODE_LTP:
                        tick = self.normalizers[Config.MODE_LTP](data, symbol, exchange)
                    elif mode == Config.MODE_QUOTE:
                        tick = self.normalizers[Config.MODE_QUOTE](
                            data, symbol, exchange
                        )
                    elif mode == Config.MODE_DEPTH:
                        tick = self.normalizers[Config.MODE_DEPTH](
                            data, symbol, exchange
                        )
                    else:
                        self.logger.debug(f"Unsupported mode {mode} for {symbol}")
                        continue

                    # Update cache
                    await self.market_cache.update(symbol, tick)

                    # Publish downstream (non‑blocking)
                    asyncio.create_task(self.publish(tick))

        except Exception as e:
            self.logger.error(f"Message processing error: {e}", exc_info=True)

    async def _on_error(self, ws, error):
        self.logger.error(f"Error: {error}")
        if self.running:
            asyncio.create_task(self._schedule_reconnection())

    async def _on_close(self, ws, code, msg):
        self.connected = False
        if self.running:
            asyncio.create_task(self._schedule_reconnection())

    # async def _send_heartbeat(self):
    #     while self.running and self.connected and self.ws_client:
    #         try:
    #             await self.ws_client.send(json.dumps({"t": "h"}))
    #             self.logger.debug("Heartbeat sent")
    #         except Exception as e:
    #             self.logger.error(f"Heartbeat error: {e}")

    #             if self.running:
    #                 asyncio.create_task(self._schedule_reconnection())

    #             break
    #         await asyncio.sleep(30)

    async def _send_heartbeat(self) -> None:
        """Send heartbeat to keep connection alive. On failure, schedule reconnection."""
        try:
            # whatever your heartbeat send logic is, e.g.:
            await self._send("ping")
        except Exception as e:
            self.logger.error(f"Heartbeat failed: {e}")
            # trigger reconnect scheduling
            await self._schedule_reconnection()
            # re-raise if you want upstream to know
            raise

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

    async def _process_subscription_message(
        self, data: dict[str, Any], subscription: dict, symbol: str, exchange: str
    ) -> None:
        try:
            mode = subscription["mode"]

            if mode == Config.MODE_LTP:
                tick = self.normalizers[Config.MODE_LTP](data, symbol, exchange)
            elif mode == Config.MODE_QUOTE:
                tick = self.normalizers[Config.MODE_QUOTE](data, symbol, exchange)
            elif mode == Config.MODE_DEPTH:
                tick = self.normalizers[Config.MODE_DEPTH](data, symbol, exchange)
            else:
                self.logger.debug(f"Unsupported mode {mode} for {symbol}")
                return

            # Update cache
            await self.market_cache.update(symbol, tick)

            # Publish downstream
            asyncio.create_task(self.publish(tick))

        except Exception as e:
            self.logger.error(
                f"Subscription message processing error: {e}", exc_info=True
            )



    # ----------------------------
    # Helpers
    # ----------------------------
    def _is_valid_market_message(self, msg_type: str, token: str) -> bool:
        if not msg_type or not token:
            return False

        valid_types = {
            Config.TOUCHLINE_FULL,
            Config.TOUCHLINE_PARTIAL,
            Config.DEPTH_FULL,
            Config.DEPTH_PARTIAL,
        }

        if msg_type not in valid_types:
            return False

        if token not in self.token_to_symbol:
            return False

        return True

    def _get_symbol_info(self, token: str) -> tuple[str, str]:
        try:
            if not token:
                return None, None
            return self.token_to_symbol.get(token, (None, None))
        except Exception as e:
            self.logger.error(f"Error resolving symbol info for token {token}: {e}")
            return None, None

    def _find_matching_subscriptions(self, token: str) -> list[dict]:
        try:
            if not token:
                return []
            return [
                sub for sub in self.subscriptions.values()
                if sub.get("token") == token
            ]
        except Exception as e:
            self.logger.error(f"Error finding subscriptions for token {token}: {e}")
            return []

    def _should_process_message(self, msg_type: str, mode: str) -> bool:
        try:
            mode_to_types = {
                Config.MODE_LTP: {Config.TOUCHLINE_FULL, Config.TOUCHLINE_PARTIAL},
                Config.MODE_QUOTE: {Config.TOUCHLINE_FULL, Config.TOUCHLINE_PARTIAL},
                Config.MODE_DEPTH: {Config.DEPTH_FULL, Config.DEPTH_PARTIAL},
            }
            return msg_type in mode_to_types.get(mode, set())
        except Exception as e:
            self.logger.error(f"Error checking message type {msg_type} for mode {mode}: {e}")
            return False





