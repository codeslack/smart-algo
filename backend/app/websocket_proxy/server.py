# file: app/websocket_proxy/server.py


import json
import asyncio
from fastapi import WebSocket
from app.websocket_proxy.broker_factory import create_broker_adapter, cleanup_all_pools
from app.utils.logging import get_logger

logger = get_logger(__name__)


class WebSocketProxy:
    """
    WebSocket proxy that manages client connections and routes subscriptions
    through broker adapter pools.
    """

    def __init__(self):
        self._clients = {}

    async def connect(self, client_id: str, websocket: WebSocket, broker: str, user_id: str):
        await websocket.accept()
        self._clients[client_id] = websocket
        wrapper = create_broker_adapter(broker, user_id)

        try:
            while True:
                msg = await websocket.receive_text()
                data = json.loads(msg)

                if data.get("action") == "subscribe":
                    symbol = data.get("symbol")
                    logger.info("Client %s subscribing to %s:%s", client_id, broker, symbol)
                    wrapper.subscribe(symbol, lambda tick: asyncio.create_task(
                        self._send(client_id, broker, "quote", tick))
                    )

                elif data.get("action") == "unsubscribe":
                    symbol = data.get("symbol")
                    logger.info("Client %s unsubscribing from %s:%s", client_id, broker, symbol)
                    wrapper.unsubscribe(symbol)

                else:
                    await websocket.send_text(json.dumps({"event": "echo", "data": data}))

        except Exception as e:
            logger.error("WebSocket error for client %s: %s", client_id, e)
            await self.disconnect(client_id)

    async def disconnect(self, client_id: str):
        self._clients.pop(client_id, None)
        logger.info("Client %s disconnected", client_id)

    async def _send(self, client_id: str, broker: str, event: str, data: dict):
        ws = self._clients.get(client_id)
        if ws:
            try:
                await ws.send_text(json.dumps({"broker": broker, "event": event, "data": data}))
            except Exception as e:
                logger.error("Send error to %s: %s", client_id, e)

    async def shutdown(self):
        await cleanup_all_pools()
        self._clients.clear()
        logger.info("WebSocketProxy shutdown complete")