# Please review this file and rewrite for fastapi
# app/broker/shoonya/streaming/shoonya_webSocket.py
"""
Shoonya WebSocket Client Implementation
Handles connection to Shoonya's market data streaming API
"""

import json
import logging
import asyncio
import time
from typing import Any, Dict, Optional, Callable, Awaitable
import websockets
from websockets.exceptions import ConnectionClosed


class ShoonyaWebSocket:
    """Shoonya WebSocket client for real-time market data (Async/FastAPI version)"""

    # Connection constants
    WS_URL = "wss://api.shoonya.com/NorenWSTP/"
    CONNECTION_TIMEOUT = 15

    # Heartbeat constants
    HEARTBEAT_INTERVAL = 30
    HEARTBEAT_TIMEOUT = 120

    # Message types
    MSG_TYPE_CONNECT = "c"
    MSG_TYPE_HEARTBEAT = "h"
    MSG_TYPE_AUTH_ACK = "ck"
    MSG_TYPE_TOUCHLINE_SUB = "t"
    MSG_TYPE_TOUCHLINE_UNSUB = "u"
    MSG_TYPE_DEPTH_SUB = "d"
    MSG_TYPE_DEPTH_UNSUB = "ud"

    # Authentication response
    AUTH_SUCCESS = "OK"

    def __init__(
        self,
        user_id: str,
        actid: str,
        susertoken: str,
        on_message: Optional[Callable[[str], Awaitable[None]]] = None,
        on_error: Optional[Callable[[Exception], Awaitable[None]]] = None,
        on_close: Optional[Callable[[int, str], Awaitable[None]]] = None,
        on_open: Optional[Callable[[], Awaitable[None]]] = None,
    ):
        """
        Initialize Shoonya WebSocket client (Async version)

        Args:
            user_id: User ID for authentication
            actid: Account ID for authentication
            susertoken: Session token for authentication
            on_message: Async callback for incoming messages
            on_error: Async callback for connection errors
            on_close: Async callback for connection close
            on_open: Async callback for connection open
        """
        # Authentication credentials
        self.user_id = user_id
        self.actid = actid
        self.susertoken = susertoken

        # Connection state
        self.ws: Optional[websockets.WebSocketClientProtocol] = None
        self.running = False
        self.connected = False

        # Async Callbacks
        self.on_message = on_message
        self.on_error = on_error
        self.on_close = on_close
        self.on_open = on_open

        # Heartbeat management
        self._last_message_time = 0
        self._heartbeat_task: Optional[asyncio.Task] = None
        self._receive_task: Optional[asyncio.Task] = None

        # Logging
        self.logger = logging.getLogger("shoonya_websocket")

    async def connect(self) -> bool:
        """
        Establish WebSocket connection with authentication (Async)

        Returns:
            bool: True if connection successful, False otherwise
        """
        if self.running:
            self.logger.warning("Already connected or connecting")
            return True

        try:
            self.running = True
            self.ws = await websockets.connect(self.WS_URL)

            # Start background tasks
            self._receive_task = asyncio.create_task(self._receive_loop())

            # Wait for authentication
            self.connected = True
            self._update_last_message_time()

            if await self._send_authentication():
                self._heartbeat_task = asyncio.create_task(self._heartbeat_worker())
                if self.on_open:
                    await self.on_open()
                return True
            else:
                await self.stop()
                return False

        except Exception as e:
            self.logger.error(f"Connection error: {e}")
            if self.on_error:
                await self.on_error(e)
            await self.stop()
            return False

    async def _receive_loop(self):
        """Main loop to receive messages from the WebSocket"""
        try:
            async for message in self.ws:
                self._update_last_message_time()
                if not await self._handle_internal_message(message):
                    if self.on_message:
                        await self.on_message(message)
        except ConnectionClosed as e:
            self.logger.info(f"WebSocket connection closed: {e.code} - {e.reason}")
            if self.on_close:
                await self.on_close(e.code, e.reason)
        except Exception as e:
            self.logger.error(f"Receive loop error: {e}")
            if self.on_error:
                await self.on_error(e)
        finally:
            self.connected = False
            await self.stop()

    async def _handle_internal_message(self, message: str) -> bool:
        """Handle internal messages (auth, heartbeat)"""
        try:
            data = json.loads(message)
            msg_type = data.get("t")

            if msg_type == self.MSG_TYPE_AUTH_ACK:
                if data.get("s") == self.AUTH_SUCCESS:
                    self.logger.info("Authentication successful")
                else:
                    self.logger.error(f"Authentication failed: {data}")
                return True
            elif msg_type == self.MSG_TYPE_HEARTBEAT:
                self.logger.debug("Received heartbeat response")
                return True
        except (json.JSONDecodeError, KeyError):
            pass
        return False

    async def _send_authentication(self) -> bool:
        """Send authentication message to server"""
        auth_msg = {
            "t": self.MSG_TYPE_CONNECT,
            "uid": self.user_id,
            "actid": self.actid,
            "source": "API",
            "susertoken": self.susertoken,
        }
        return await self._send_message(auth_msg, "authentication")

    async def _heartbeat_worker(self):
        """Periodic heartbeat and health check"""
        while self.running and self.connected:
            try:
                await asyncio.sleep(self.HEARTBEAT_INTERVAL)

                if self.running and self.connected:
                    # Send heartbeat
                    await self._send_message(
                        {"t": self.MSG_TYPE_HEARTBEAT}, "heartbeat"
                    )

                    # Check health
                    time_since_message = time.time() - self._last_message_time
                    if time_since_message > self.HEARTBEAT_TIMEOUT:
                        self.logger.error("Connection timeout - no messages received")
                        await self.stop()
                        break
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Heartbeat worker error: {e}")
                break

    async def stop(self):
        """Stop the WebSocket connection and cleanup resources"""
        self.running = False
        self.connected = False

        if self._heartbeat_task:
            self._heartbeat_task.cancel()

        if self.ws:
            try:
                await self.ws.close()
            except Exception:
                pass
            self.ws = None

        if self._receive_task:
            # We don't necessarily want to cancel the receive task if it's already finishing
            # but we should wait for it if possible.
            pass

    def _update_last_message_time(self):
        self._last_message_time = time.time()

    async def _send_message(
        self, message_dict: Dict[str, Any], operation_name: str
    ) -> bool:
        if not self.ws or not self.connected:
            self.logger.warning(f"Cannot send {operation_name}: not connected")
            return False
        try:
            await self.ws.send(json.dumps(message_dict))
            self.logger.debug(f"Sent {operation_name}")
            return True
        except Exception as e:
            self.logger.error(f"Failed to send {operation_name}: {e}")
            return False

    # Subscription Methods
    async def subscribe_touchline(self, scrip_list: str) -> bool:
        return await self._send_message(
            {"t": self.MSG_TYPE_TOUCHLINE_SUB, "k": scrip_list}, "touchline sub"
        )

    async def unsubscribe_touchline(self, scrip_list: str) -> bool:
        return await self._send_message(
            {"t": self.MSG_TYPE_TOUCHLINE_UNSUB, "k": scrip_list}, "touchline unsub"
        )

    async def subscribe_depth(self, scrip_list: str) -> bool:
        return await self._send_message(
            {"t": self.MSG_TYPE_DEPTH_SUB, "k": scrip_list}, "depth sub"
        )

    async def unsubscribe_depth(self, scrip_list: str) -> bool:
        return await self._send_message(
            {"t": self.MSG_TYPE_DEPTH_UNSUB, "k": scrip_list}, "depth unsub"
        )

    # Utility Methods
    def is_connected(self) -> bool:
        """
        Check if WebSocket is currently connected

        Returns:
            bool: True if connected, False otherwise
        """
        return self.connected and self.running

    def get_connection_info(self) -> dict[str, Any]:
        """
        Get connection information for debugging

        Returns:
            Dict: Connection state information
        """
        return {
            "connected": self.connected,
            "running": self.running,
            "user_id": self.user_id,
            "actid": self.actid,
            "ws_url": self.WS_URL,
            "last_message_time": self._last_message_time,
        }



# # Example FastAPI integration
# from app.broker.shoonya.streaming.shoonya_webSocket import ShoonyaWebSocket

# async def on_message(msg):
#     print(f"Received: {msg}")

# shoonya = ShoonyaWebSocket(
#     user_id="YOUR_ID", 
#     actid="YOUR_ACTID", 
#     susertoken="YOUR_TOKEN",
#     on_message=on_message
# )

# @app.on_event("startup")
# async def startup_event():
#     await shoonya.connect()
#     await shoonya.subscribe_touchline("NSE:RELIANCE-EQ")