# file: app/broker/mock/streaming/mock_websocket.py


import asyncio
import json
from typing import Callable, Dict, Any
from app.utils.logging import get_logger

logger = get_logger(__name__)

class MockWebSocket:
    """
    Simulates a WebSocket connection for the mock broker.
    Generates fake ticks/events periodically.
    """

    def __init__(self):
        self._running = False
        self._callback: Callable[[Dict[str, Any]], None] = lambda _: None

    async def connect(self):
        self._running = True
        logger.info("MockWebSocket connected")
        asyncio.create_task(self._run())

    async def disconnect(self):
        self._running = False
        logger.info("MockWebSocket disconnected")

    def set_callback(self, callback: Callable[[Dict[str, Any]], None]):
        self._callback = callback

    async def _run(self):
        while self._running:
            await asyncio.sleep(1)
            tick = {
                "symbol": "MOCKSYM",
                "price": round(100 + (asyncio.get_event_loop().time() % 10), 2),
                "timestamp": asyncio.get_event_loop().time(),
            }
            try:
                self._callback(tick)
            except Exception as e:
                logger.error("MockWebSocket callback error: %s", e)




                