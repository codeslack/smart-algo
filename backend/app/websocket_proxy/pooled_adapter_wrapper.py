# file: app/websocket_proxy/pooled_adapter_wrapper.py


from typing import Optional, Dict, Any, Type

from app.websocket_proxy.connection_pool import ConnectionPool
from app.websocket_proxy.base_adapter import (
    BaseBrokerWebSocketAdapter,
    ERROR_CODES,
    MAX_SYMBOLS_PER_WEBSOCKET,
    MAX_WEBSOCKET_CONNECTIONS,
)


class PooledAdapterWrapper:
    def __init__(
        self,
        adapter_cls,
        broker_name: str,
        max_symbols_per_connection: Optional[int] = None,
        max_connections: Optional[int] = None,
    ):
        self._max_symbols = max_symbols_per_connection or MAX_SYMBOLS_PER_WEBSOCKET
        self._max_connections = max_connections or MAX_WEBSOCKET_CONNECTIONS

        self.pool = ConnectionPool(
            adapter_cls,
            broker_name,
            self._max_symbols,
            self._max_connections,
        )

    def subscribe(self, channel: str, callback):
        self.pool.subscribe(channel, callback)

    def unsubscribe(self, channel: str):
        self.pool.unsubscribe(channel)

    async def disconnect(self):
        await self.pool.disconnect()

    def get_stats(self) -> dict:
        return self.pool.get_stats()
