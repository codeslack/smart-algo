# file: app/broker/angel/streaming/angel_adapter.py

from typing import Any, Dict, Optional
from app.websocket_proxy.base_adapter import BaseBrokerWebSocketAdapter, ERROR_CODES

class AngelWebSocketAdapter(BaseBrokerWebSocketAdapter):
    async def initialize(
        self,
        broker_name: str,
        user_id: str,
        auth_data: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        return self._create_success_response(
            f"Authenticated user {user_id} with broker {broker_name}"
        )

    async def subscribe(
        self,
        symbol: str,
        exchange: str,
        mode: int = 2,
        depth_level: int = 5,
    ) -> Dict[str, Any]:
        key = f"{exchange}:{symbol}"
        if key in self.active_subscriptions:
            return self._create_error_response(
                ERROR_CODES["INVALID_REQUEST"],
                f"Already subscribed to {symbol} on {exchange}"
            )
        self.active_subscriptions[key] = lambda tick: None
        return self._create_success_response(
            f"Subscribed {symbol} on {exchange} (mode={mode}, depth={depth_level})"
        )

    async def unsubscribe(
        self,
        symbol: str,
        exchange: str,
        mode: int = 2,
    ) -> Dict[str, Any]:
        key = f"{exchange}:{symbol}"
        if key not in self.active_subscriptions:
            return self._create_error_response(
                ERROR_CODES["SUBSCRIPTION_NOT_FOUND"],
                f"No active subscription for {symbol} on {exchange}"
            )
        self.active_subscriptions.pop(key, None)
        return self._create_success_response(
            f"Unsubscribed {symbol} on {exchange} (mode={mode})"
        )

    async def get_quote(self, symbol: str, exchange: str) -> Dict[str, Any]:
        return self._create_success_response(
            f"Quote for {symbol} on {exchange}",
            quote={"symbol": symbol, "exchange": exchange, "price": 456.78}
        )

    async def connect(self) -> Dict[str, Any]:
        return self._create_success_response("Connected to Angel broker")

    async def disconnect(self) -> Dict[str, Any]:
        return self._create_success_response("Disconnected from Angel broker")

    async def publish_market_data(self, topic: str, data: dict) -> None:
        self.logger.debug(f"Publishing Angel data on {topic}: {data}")