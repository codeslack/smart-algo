# file: app/broker/shoonya/streaming/shoonya_websocket.py


import json
import asyncio
from typing import Any, Callable, Awaitable, Optional
from websockets.legacy.client import WebSocketClientProtocol, connect
from websockets.exceptions import ConnectionClosed
from app.utils.logging import get_logger

logger = get_logger("shoonya_websocket")


class ShoonyaWebSocket:
    WS_URL: str = "wss://api.shoonya.com/NorenWSTP/"
    HEARTBEAT_INTERVAL: int = 30

    def __init__(
        self,
        user_id: str,
        actid: str,
        susertoken: str,
        on_message: Optional[Callable[[dict[str, Any]], Awaitable[None]]] = None,
        on_error: Optional[Callable[[Exception], Awaitable[None]]] = None,
        on_close: Optional[Callable[[int, str], Awaitable[None]]] = None,
        on_open: Optional[Callable[[], Awaitable[None]]] = None,
    ) -> None:
        self.user_id = user_id
        self.actid = actid
        self.susertoken = susertoken
        self.ws: WebSocketClientProtocol | None = None
        self.connected: bool = False
        self.on_message = on_message
        self.on_error = on_error
        self.on_close = on_close
        self.on_open = on_open
        self._heartbeat_task: asyncio.Task[None] | None = None

    async def connect(self) -> bool:
        try:
            self.ws = await connect(self.WS_URL)
            self.connected = True
            await self._send_authentication()
            asyncio.create_task(self._receive_loop())
            self._heartbeat_task = asyncio.create_task(self._heartbeat_loop())
            return True
        except Exception as e:
            logger.exception(f"Failed to connect: {e}")
            return False

    async def _send_authentication(self) -> None:
        if self.ws is None:
            raise RuntimeError("WebSocket not connected")
        auth_msg = {
            "t": "c",
            "uid": self.user_id,
            "actid": self.actid,
            "susertoken": self.susertoken,
        }
        await self.ws.send(json.dumps(auth_msg))

    async def _receive_loop(self) -> None:
        if self.ws is None:
            return
        try:
            async for message in self.ws:
                data = json.loads(message)
                if self.on_message:
                    if asyncio.iscoroutinefunction(self.on_message):
                        await self.on_message(data)
                    else:
                        self.on_message(data)
        except ConnectionClosed as e:
            logger.warning(f"Connection closed: {e.code} {e.reason}")
        except Exception as e:
            logger.exception(f"Receive loop error: {e}")

    async def _heartbeat_loop(self) -> None:
        if self.ws is None:
            return
        while self.connected:
            await asyncio.sleep(self.HEARTBEAT_INTERVAL)
            try:
                if self.ws.open:
                    await self.ws.send(json.dumps({"t": "h"}))
                else:
                    break
            except Exception as e:
                logger.warning(f"Heartbeat failed: {e}")
                break

    async def disconnect(self) -> None:
        self.connected = False
        if self._heartbeat_task:
            self._heartbeat_task.cancel()
        if self.ws:
            await self.ws.close()
        self.on_message = None  # ensure callback cleared
