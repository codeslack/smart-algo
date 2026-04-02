# app/broker/shoonya/streaming/shoonya_adapter.py
"""
Shoonya WebSocket Adapter - FastAPI Native Implementation
"""

import uuid
import json
import logging
import asyncio
from typing import Any, Dict, List, Optional, Set
from pydantic import BaseModel, ConfigDict, Field, BeforeValidator
from typing_extensions import Annotated

from app.websocket_proxy.base_adapter import BaseBrokerWebSocketAdapter
from app.crud.broker_credential_crud import get_authToken_by_broker_id
from app.broker.shoonya.streaming.shoonya_mapping import ShoonyaExchangeMapper
from app.broker.shoonya.streaming.shoonya_websocket import ShoonyaWebSocket

logger = logging.getLogger("shoonya_adapter")

# Base configuration for all models
model_config = ConfigDict(populate_by_name=True, extra="ignore")


# --- Configuration using Pydantic Settings is preferred in FastAPI ---
class AdapterSettings(BaseModel):
    model_config = model_config

    # Connection Settings
    MAX_RECONNECT_ATTEMPTS: int = 10
    BASE_RECONNECT_DELAY: int = 5
    MAX_RECONNECT_DELAY: int = 60
    CACHE_COMPLETENESS_THRESHOLD: float = 0.3
    WEBSOCKET_TIMEOUT: int = 30

    """Market data modes"""
    MODE_LTP: int = 1
    MODE_QUOTE: int = 2
    MODE_DEPTH: int = 3

    """Shoonya's internal message codes"""
    AUTH: str = "ck"
    TOUCHLINE_FULL: str = "tf"
    TOUCHLINE_PARTIAL: str = "tk"
    DEPTH_FULL: str = "df"
    DEPTH_PARTIAL: str = "dk"


config = AdapterSettings()

# Type-Safe Data Coercion (Replaces safe_float/int)
def coerce_float(v: Any) -> float:
    if v in (None, "", "-", "null"): return 0.0
    try: return float(v)
    except (ValueError, TypeError): return 0.0

def coerce_int(v: Any) -> int:
    if v in (None, "", "-", "null"): return 0
    try: return int(float(v))
    except (ValueError, TypeError): return 0

SafeFloat = Annotated[float, BeforeValidator(coerce_float)]
SafeInt = Annotated[int, BeforeValidator(coerce_int)]

class MarketDataCache:
    """Manages market data caching with async safety for FastAPI"""

    # Defined as constants to avoid re-allocation during merge logic
    BASIC_FIELDS = [
        "lp",
        "o",
        "h",
        "l",
        "c",
        "v",
        "ap",
        "pc",
        "ltq",
        "ltt",
        "tbq",
        "tsq",
    ]
    OHLC_FIELDS = {"o", "h", "l", "c", "ap"}

    def __init__(self):
        self._cache: Dict[str, Any] = {}
        self._initialized_tokens: Set[str] = set()
        self._lock = asyncio.Lock()  # Async lock for the event loop
        self.logger = logging.getLogger("market_cache")

    async def get(self, token: str) -> Dict[str, Any]:
        """Get cached data for a token (Asynchronous)"""
        async with self._lock:
            return self._cache.get(token, {}).copy()

    async def update(self, token: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Update cache with new data and return merged result (Asynchronous)"""
        async with self._lock:
            cached_data = self._cache.get(token, {})
            merged_data = self._merge_data(cached_data, data)
            self._cache[token] = merged_data

            if token not in self._initialized_tokens:
                self._initialized_tokens.add(token)
                self._log_cache_initialization(token, data)

            return merged_data.copy()

    async def clear(self, token: Optional[str] = None) -> None:
        """Clear cache for specific token or all tokens (Asynchronous)"""
        async with self._lock:
            if token:
                self._cache.pop(token, None)
                self._initialized_tokens.discard(token)
                self.logger.info(f"Cleared cache for token {token}")
            else:
                size = len(self._cache)
                self._cache.clear()
                self._initialized_tokens.clear()
                self.logger.info(f"Cleared all cached market data ({size} tokens)")

    async def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics (Asynchronous)"""
        async with self._lock:
            return {
                "total_tokens": len(self._cache),
                "initialized_tokens": len(self._initialized_tokens),
                "tokens": list(self._cache.keys()),
            }

    def _merge_data(self, cached: Dict, new: Dict) -> Dict:
        """Smart merge logic for market data"""
        merged = cached.copy()

        for key, value in new.items():
            # Logic: Skip updating if the new value is zero but we have a valid cached OHLC value
            if key in self.OHLC_FIELDS and self._is_zero(value):
                cached_val = cached.get(key)
                if cached_val is not None and not self._is_zero(cached_val):
                    continue
            merged[key] = value

        # Ensure any missing fields in the new update are filled by existing cache
        for key, value in cached.items():
            if key not in new:
                merged[key] = value

        return merged

    def _is_zero(self, value: Any) -> bool:
        """Check if value represents zero or null"""
        return value in (None, "", "0", 0, "0.0", 0.0)

    def _log_cache_initialization(self, token: str, data: Dict) -> None:
        """Log cache initialization details"""
        present_fields = sum(1 for field in self.BASIC_FIELDS if field in data)
        completeness = present_fields / len(self.BASIC_FIELDS)
        self.logger.info(
            f"Init cache: {token} | {present_fields}/{len(self.BASIC_FIELDS)} fields ({completeness:.1%})"
        )


# --- Schema for Type Safety and Documentation ---
class LTPResponse(BaseModel):
    """Normalized LTP Data Structure"""

    mode: int = config.MODE_LTP
    ltp: Optional[SafeFloat] = Field(None, alias="lp")
    shoonya_timestamp: Optional[SafeInt] = Field(None, alias="ltt")

    # This allows the model to accept either the alias (Shoonya keys)
    # or the field names during initialization
    model_config = {"populate_by_name": True}


class LTPNormalizer:
    """Handles LTP mode data normalization for FastAPI"""

    @staticmethod
    def normalize(data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Normalizes Shoonya LTP data.
        Using Pydantic's .model_dump() for clean dictionary output.
        """
        # The model automatically handles the 'safe_float' and 'safe_int'
        # logic via Pydantic's internal coercion.
        normalized = LTPResponse(**data)

        return normalized.model_dump(exclude_none=True)


class QuoteResponse(BaseModel):
    model_config = model_config

    mode: int = config.MODE_QUOTE

    ltp: Optional[SafeFloat] = Field(None, alias="lp")
    volume: Optional[SafeInt] = Field(None, alias="v")
    open: Optional[SafeFloat] = Field(None, alias="o")
    high: Optional[SafeFloat] = Field(None, alias="h")
    low: Optional[SafeFloat] = Field(None, alias="l")
    close: Optional[SafeFloat] = Field(None, alias="c")
    average_price: Optional[SafeFloat] = Field(None, alias="ap")
    percent_change: Optional[SafeFloat] = Field(None, alias="pc")
    last_quantity: Optional[SafeInt] = Field(None, alias="ltq")
    last_trade_time: Optional[str] = Field(None, alias="ltt")
    shoonya_timestamp: Optional[SafeInt] = Field(None, alias="ltt")


class DepthLevel(BaseModel):
    price: Optional[SafeFloat] = None
    quantity: Optional[SafeInt] = None
    orders: Optional[SafeInt] = None


class DepthResponse(QuoteResponse):
    mode: int = config.MODE_DEPTH
    total_buy_quantity: Optional[SafeInt] = Field(None, alias="tbq")
    total_sell_quantity: Optional[SafeInt] = Field(None, alias="tsq")
    upper_circuit: Optional[SafeFloat] = Field(None, alias="uc")
    lower_circuit: Optional[SafeFloat] = Field(None, alias="lc")
    high_52_week: Optional[SafeFloat] = Field(None, alias="52h")
    low_52_week: Optional[SafeFloat] = Field(None, alias="52l")
    total_traded_value: Optional[SafeInt] = Field(None, alias="toi")
    depth: Optional[Dict[str, List[DepthLevel]]] = None
    depth_level: Optional[SafeInt] = None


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
            config.MODE_LTP: LTPNormalizer(),
            config.MODE_QUOTE: QuoteResponse(),
            config.MODE_DEPTH: DepthResponse(),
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
        mode: int = config.MODE_QUOTE,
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

        if mode in [config.MODE_LTP, config.MODE_QUOTE]:
            if self.ws_subscription_refs[scrip]["touchline_count"] == 0:
                self.ws_client.subscribe_touchline(scrip)
            self.ws_subscription_refs[scrip]["touchline_count"] += 1
        elif mode == config.MODE_DEPTH:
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

            if msg_type == config.AUTH:
                self.logger.info(f"Authentication response: {data}")
                await self._on_open(ws)
                return

            if msg_type in (
                config.TOUCHLINE_FULL,
                config.TOUCHLINE_PARTIAL,
                config.DEPTH_FULL,
                config.DEPTH_PARTIAL,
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
                    if mode == config.MODE_LTP:
                        tick = self.normalizers[config.MODE_LTP](data, symbol, exchange)
                    elif mode == config.MODE_QUOTE:
                        tick = self.normalizers[config.MODE_QUOTE](data, symbol, exchange)
                    elif mode == config.MODE_DEPTH:
                        tick = self.normalizers[config.MODE_DEPTH](data, symbol, exchange)
                    else:
                        self.logger.debug(f"Unsupported mode {mode} for {symbol}")
                        continue

                    # Update cache
                    self.market_cache.update(symbol, tick)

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

    async def _send_heartbeat(self):
        while self.running and self.connected and self.ws_client:
            try:
                await self.ws_client.send(json.dumps({"t": "h"}))
                self.logger.debug("Heartbeat sent")
            except Exception as e:
                self.logger.error(f"Heartbeat error: {e}")

                if self.running:
                    asyncio.create_task(self._schedule_reconnection())

                break
            await asyncio.sleep(30)

    async def _schedule_reconnection(self):
        if self.reconnect_attempts >= config.MAX_RECONNECT_ATTEMPTS:
            return

        delay = min(
            config.BASE_RECONNECT_DELAY * (2**self.reconnect_attempts),
            config.MAX_RECONNECT_DELAY,
        )
        self.reconnect_attempts += 1
        await asyncio.sleep(delay)
        await self.connect()

    def _process_subscription_message(
        self, data: dict[str, Any], subscription: dict, symbol: str, exchange: str
    ) -> None:
        try:
            mode = subscription["mode"]

            if mode == config.MODE_LTP:
                tick = self.normalizers[config.MODE_LTP](data, symbol, exchange)
            elif mode == config.MODE_QUOTE:
                tick = self.normalizers[config.MODE_QUOTE](data, symbol, exchange)
            elif mode == config.MODE_DEPTH:
                tick = self.normalizers[config.MODE_DEPTH](data, symbol, exchange)
            else:
                self.logger.debug(f"Unsupported mode {mode} for {symbol}")
                return

            # Update cache
            self.market_cache.update(symbol, tick)

            # Publish downstream
            asyncio.create_task(self.publish(tick))

        except Exception as e:
            self.logger.error(f"Subscription message processing error: {e}", exc_info=True)

    def _is_valid_market_message(self, msg_type: str, token: str) -> bool:
        """Validate market message"""
        return msg_type and token and token in self.token_to_symbol

    def _get_symbol_info(self, token: str) -> tuple:
        """Get symbol and exchange from token"""
        return self.token_to_symbol.get(token, (None, None))

    def _find_matching_subscriptions(self, token: str) -> list[dict]:
        """Find all subscriptions matching the token"""
        with self.lock:
            return [sub for sub in self.subscriptions.values() if sub["token"] == token]

    def _should_process_message(self, msg_type: str, mode: int) -> bool:
        """Determine if message should be processed for given mode"""
        touchline_messages = {config.TOUCHLINE_FULL, config.TOUCHLINE_PARTIAL}
        depth_messages = {config.DEPTH_FULL, config.DEPTH_PARTIAL}

        if mode in [config.MODE_LTP, config.MODE_QUOTE]:
            return msg_type in touchline_messages
        elif mode == config.MODE_DEPTH:
            return msg_type in depth_messages

        return False
