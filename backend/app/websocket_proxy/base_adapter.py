# file: app/websocket_proxy/base_adapter.py


import abc
from typing import Dict, Any, Callable

from app.schemas.order import OrderRequest
from app.core.config import settings
from app.utils.logging import get_logger

logger = get_logger(__name__)

# System-wide limits
MAX_SYMBOLS_PER_WEBSOCKET: int = int(settings.max_symbols_per_websocket)
MAX_WEBSOCKET_CONNECTIONS: int = int(settings.max_websocket_connections)
ENABLE_CONNECTION_POOLING: bool = str(settings.enable_connection_pooling).lower() == "true"

ERROR_CODES = {
    "MAX_CONNECTIONS_EXCEEDED": "E001",
    "MAX_SYMBOLS_EXCEEDED": "E002",
    "CONNECTION_FAILED": "E003",
    "UNKNOWN_ERROR": "E999",
}

class BaseBrokerWebSocketAdapter(abc.ABC):
    """
    Abstract base class for broker WebSocket adapters.
    Defines lifecycle, subscription, and monitoring contracts.
    """

    def __init__(self, max_symbols_per_connection: int = MAX_SYMBOLS_PER_WEBSOCKET):
        self._running: bool = False
        self._subscribers: Dict[str, Callable[[Dict[str, Any]], None]] = {}
        self.max_symbols_per_connection = max_symbols_per_connection

    # ---- Lifecycle ----
    @abc.abstractmethod
    def start(self) -> None:
        """Start the adapter connection and streaming loop."""
        raise NotImplementedError

    @abc.abstractmethod
    def stop(self) -> None:
        """Stop the adapter connection and streaming loop."""
        raise NotImplementedError

    # ---- Subscription ----
    def subscribe(self, symbol: str, callback: Callable[[Dict[str, Any]], None]) -> bool:
        if len(self._subscribers) >= self.max_symbols_per_connection:
            logger.warning("Subscription limit exceeded for symbol=%s", symbol)
            return False
        self._subscribers[symbol] = callback
        return True

    def unsubscribe(self, symbol: str) -> None:
        self._subscribers.pop(symbol, None)

    # ---- Optional Trading ----
    async def place_order(self, order: OrderRequest) -> dict:
        """
        Optional: Override in concrete adapters that support trading.
        Default implementation raises NotImplementedError.
        """
        raise NotImplementedError("Order placement not supported for this adapter")        

    # ---- Notification ----
    def _notify(self, symbol: str, tick: Dict[str, Any]) -> None:
        callback = self._subscribers.get(symbol)
        if callback:
            try:
                callback(tick)
            except Exception as e:
                logger.error("Notify error for symbol=%s: %s", symbol, e)

    # ---- Monitoring ----
    def get_stats(self) -> dict:
        return {
            "running": self._running,
            "symbols": list(self._subscribers.keys()),
            "max_symbols_per_connection": self.max_symbols_per_connection,
            "connections": 1 if self._running else 0,
        }