# app/broker/shoonya/streaming/shoonya_adapter.py
"""
Shoonya WebSocket Adapter - FastAPI Native Implementation
"""

import logging
import asyncio
from typing import Any, Dict, List, Optional, Set
from pydantic import BaseModel, ConfigDict, Field, BeforeValidator
from typing_extensions import Annotated


from app.broker.shoonya.streaming.shoonya_mapping import ShoonyaExchangeMapper
# from .shoonya_websocket import ShoonyaWebSocket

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


# --- FastAPI Usage Example ---
"""
@app.websocket("/ws/ltp")
async def ltp_stream(websocket: WebSocket):
    await websocket.accept()
    raw_data = {"lp": "123.45", "ltt": "1678901234"}
    clean_data = LTPNormalizer.normalize(raw_data)
    await websocket.send_json(clean_data)
"""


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


class MarketNormalizer:
    @staticmethod
    def normalize_quote(data: Dict[str, Any]) -> Dict[str, Any]:
        return QuoteResponse(**data).model_dump(exclude_none=True)

    @staticmethod
    def normalize_depth(data: Dict[str, Any], msg_type: str) -> Dict[str, Any]:
        # Initialize with aliased data
        res = DepthResponse(**data)

        # Add Depth nested structure if it's a depth message
        if msg_type in (config.DEPTH_FULL, config.DEPTH_PARTIAL):
            res.depth_level = 5
            res.depth = {
                "buy": [
                    DepthLevel(
                        price=data.get(f"bp{i}"),
                        quantity=data.get(f"bq{i}"),
                        orders=data.get(f"bo{i}"),
                    )
                    for i in range(1, 6)
                ],
                "sell": [
                    DepthLevel(
                        price=data.get(f"sp{i}"),
                        quantity=data.get(f"sq{i}"),
                        orders=data.get(f"so{i}"),
                    )
                    for i in range(1, 6)
                ],
            }

        return res.model_dump(exclude_none=True)


class ShoonyaAdapter():
    """
    FastAPI-ready Adapter.
    In FastAPI, this would be initialized as a Singleton or via Dependency Injection.
    """

    def __init__(self):
        self.cache = MarketDataCache()
        self.ws: Optional[ShoonyaWebSocket] = None
        self.is_running = False

    async def start(self):
        """Async start method instead of threading"""
        # Logic to initialize ShoonyaWebSocket goes here
        self.is_running = True
        logger.info("Shoonya Adapter Started")

    async def on_message(self, message: str):
        """Handle incoming WS messages asynchronously"""
        data = json.loads(message)
        token = data.get("tk")
        if token:
            updated_data = await self.cache.update(token, data)
            # Emit to FastAPI websockets or broadcast logic here
