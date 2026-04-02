# file: app/broker/mock/streaming/mock_adapter.py

import asyncio
import json
import random
from typing import Dict, Any, Callable
from app.websocket_proxy.base_adapter import BaseBrokerWebSocketAdapter
from app.utils.logging import get_logger

logger = get_logger(__name__)


class MockWebSocketAdapter(BaseBrokerWebSocketAdapter):
    """
    Mock adapter simulating a broker WebSocket connection.
    Supports symbol subscriptions and enforces max_symbols_per_connection.
    """

    def __init__(self, max_symbols_per_connection: int = 1000):
        self._running = False
        self._subscribers: Dict[str, Callable[[Dict[str, Any]], None]] = {}
        self.max_symbols_per_connection = max_symbols_per_connection

    def start(self):
        """Start the mock streaming loop."""
        if self._running:
            return
        self._running = True
        asyncio.create_task(self._run())
        logger.info("MockWebSocketAdapter started")

    def stop(self):
        """Stop the streaming loop."""
        self._running = False
        logger.info("MockWebSocketAdapter stopped")

    async def _run(self):
        """Background task that generates fake ticks for subscribed symbols."""
        while self._running:
            await asyncio.sleep(1)
            for symbol, callback in self._subscribers.items():
                tick = {
                    "symbol": symbol,
                    "price": round(random.uniform(100, 200), 2),
                    "timestamp": asyncio.get_event_loop().time(),
                }
                try:
                    callback(tick)
                except Exception as e:
                    logger.error("Mock notify error for %s: %s", symbol, e)

    def subscribe(self, symbol: str, callback: Callable[[Dict[str, Any]], None]) -> bool:
        """
        Subscribe to a symbol. Returns False if max_symbols_per_connection exceeded.
        """
        if len(self._subscribers) >= self.max_symbols_per_connection:
            logger.warning(
                "Max symbols per connection exceeded for Mock adapter (limit=%s)",
                self.max_symbols_per_connection,
            )
            return False
        self._subscribers[symbol] = callback
        logger.info("Subscribed to symbol=%s", symbol)
        return True

    def unsubscribe(self, symbol: str):
        """Remove a subscription if present."""
        if symbol in self._subscribers:
            self._subscribers.pop(symbol, None)
            logger.info("Unsubscribed from symbol=%s", symbol)

    def get_stats(self) -> dict:
        """Return stats for monitoring."""
        return {
            "connections": 1 if self._running else 0,
            "symbols": list(self._subscribers.keys()),
            "max_symbols_per_connection": self.max_symbols_per_connection,
        }