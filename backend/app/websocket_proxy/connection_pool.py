# file: app/websocket_proxy/connection_pool.py

import asyncio
from typing import List, Callable, Dict, Any
from app.websocket_proxy.base_adapter import BaseBrokerWebSocketAdapter
from app.websocket_proxy.heartbeat import HeartbeatManager
from app.utils.logging import get_logger

logger = get_logger(__name__)


class ConnectionPool:
    """
    Manages multiple WebSocket adapter connections for a broker.
    Enforces max_symbols_per_connection and max_connections limits.
    Each adapter is automatically monitored with a HeartbeatManager.
    """

    def __init__(
        self,
        adapter_cls,
        broker_name: str,
        max_symbols_per_connection: int = 1000,
        max_connections: int = 3,
        heartbeat_interval: int = 5,
        heartbeat_timeout: int = 10,
    ):
        self.adapter_cls = adapter_cls
        self.broker_name = broker_name
        self.max_symbols_per_connection = max_symbols_per_connection
        self.max_connections = max_connections
        self.heartbeat_interval = heartbeat_interval
        self.heartbeat_timeout = heartbeat_timeout
        self.connections: List[BaseBrokerWebSocketAdapter] = []
        self.heartbeats: Dict[BaseBrokerWebSocketAdapter, HeartbeatManager] = {}

    def _attach_heartbeat(self, conn: BaseBrokerWebSocketAdapter):
        hb = HeartbeatManager(conn, interval=self.heartbeat_interval, timeout=self.heartbeat_timeout)
        hb.start()
        self.heartbeats[conn] = hb
        logger.info("Heartbeat attached for broker=%s", self.broker_name)

    def get_or_create_connection(self) -> BaseBrokerWebSocketAdapter:
        if (
            not self.connections
            or len(self.connections[-1]._subscribers) >= self.max_symbols_per_connection
        ):
            if len(self.connections) >= self.max_connections:
                raise RuntimeError(f"Max connections reached for {self.broker_name}")
            conn = self.adapter_cls(self.max_symbols_per_connection)
            conn.start()
            self.connections.append(conn)
            self._attach_heartbeat(conn)
            logger.info("New connection created for broker=%s", self.broker_name)
        return self.connections[-1]

    def subscribe(self, symbol: str, callback: Callable[[Dict[str, Any]], None]):
        conn = self.get_or_create_connection()
        ok = conn.subscribe(symbol, callback)

        if ok is False:
            if len(self.connections) >= self.max_connections:
                raise RuntimeError(f"Max connections reached for {self.broker_name}")
            new_conn = self.adapter_cls(self.max_symbols_per_connection)
            new_conn.start()
            self.connections.append(new_conn)
            self._attach_heartbeat(new_conn)
            logger.info(
                "New connection created for broker=%s due to symbol limit",
                self.broker_name,
            )
            new_conn.subscribe(symbol, callback)

    def unsubscribe(self, symbol: str):
        for conn in self.connections:
            conn.unsubscribe(symbol)

    async def disconnect(self):
        for conn in self.connections:
            conn.stop()
        self.connections.clear()
        self.heartbeats.clear()
        logger.info("All connections disconnected for broker=%s", self.broker_name)

    def get_stats(self) -> dict:
        return {
            "broker": self.broker_name,
            "connections": len(self.connections),
            "max_symbols_per_connection": self.max_symbols_per_connection,
            "max_connections": self.max_connections,
            "symbols": [list(conn._subscribers.keys()) for conn in self.connections],
            "heartbeat_managers": len(self.heartbeats),
        }