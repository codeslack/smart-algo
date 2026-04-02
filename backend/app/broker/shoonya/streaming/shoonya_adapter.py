# file: app/broker/shoonya/streaming/shoonya_adapter.py


import asyncio
import json
import httpx
from typing import Any, Callable

from app.broker.shoonya.streaming.shoonya_websocket import ShoonyaWebSocket
from app.websocket_proxy.base_adapter import BaseBrokerWebSocketAdapter
from app.schemas.order import OrderRequest
from app.utils.logging import get_logger

logger = get_logger("shoonya_adapter")


class ShoonyaWebSocketAdapter(BaseBrokerWebSocketAdapter):
    def __init__(self) -> None:
        super().__init__()
        self.client: ShoonyaWebSocket | None = None
        # 🔹 Track subscriptions for replay
        self._subscriptions: dict[str, Callable] = {}

    def login(self, creds: dict[str, Any]) -> dict[str, str]:
        self.client = ShoonyaWebSocket(
            user_id=creds["userid"],
            actid=creds["actid"],
            susertoken=creds["susertoken"],
        )
        logger.info(f"Shoonya adapter login for user {creds['userid']}")
        asyncio.create_task(self.client.connect())
        return {"status": "logged_in", "user": creds["userid"]}

    def subscribe(self, symbol: str, callback: Callable) -> bool:
        if not self.client or not self.client.ws:
            raise RuntimeError("Shoonya adapter not connected")

        # 🔹 Remember subscription
        self._subscriptions[symbol] = callback
        self.client.on_message = callback

        try:
            exchange, token = symbol.split(":")
        except ValueError:
            logger.error(f"Invalid symbol format: {symbol}")
            return False

        sub_msg = {"t": "t", "e": exchange, "tk": token}
        asyncio.create_task(self.client.ws.send(json.dumps(sub_msg)))  # type: ignore
        logger.info(f"Subscribed to {exchange}:{token}")
        return True

    def subscribe_many(self, symbols: list[str], callback: Callable) -> list[bool]:
        return [self.subscribe(sym, callback) for sym in symbols]

    async def disconnect(self) -> None:
        if self.client:
            await self.client.disconnect()
            logger.info("Shoonya adapter disconnected")

    def start(self) -> None:
        logger.info("Shoonya adapter start called")
        if self.client:
            asyncio.create_task(self.client.connect())

    def stop(self) -> None:
        logger.info("Shoonya adapter stop called")
        if self.client:
            asyncio.create_task(self.client.disconnect())

    async def reconnect(self) -> bool:
        """Reconnect and replay subscriptions."""
        if not self.client:
            return False
        await self.client.connect()
        for symbol, cb in self._subscriptions.items():
            self.subscribe(symbol, cb)
        logger.info("Shoonya adapter reconnected and subscriptions replayed")
        return True

    async def place_order(self, order: OrderRequest) -> dict:
        """
        Example order placement via Shoonya REST API.
        """
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                "https://api.shoonya.com/NorenWClient/PlaceOrder",
                json=order.model_dump(exclude_none=True)
            )
            return resp.json()
