import json
import logging
import asyncio
import time
from typing import Any, Dict, Optional, Callable, Awaitable
import websockets
from websockets.exceptions import ConnectionClosed

class ShoonyaError(Exception):
    """Base exception for Shoonya WebSocket client"""
    pass

class ShoonyaConnectionError(ShoonyaError):
    """Raised when connection to Shoonya server fails"""
    pass

class ShoonyaAuthError(ShoonyaError):
    """Raised when authentication with Shoonya server fails"""
    pass

class ShoonyaSubscriptionError(ShoonyaError):
    """Raised when subscription/unsubscription operation fails"""
    pass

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
        auto_reconnect: bool = True,
        reconnect_delay: float = 2.0,
        max_reconnect_delay: float = 60.0,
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
            auto_reconnect: Whether to automatically reconnect on connection loss
            reconnect_delay: Initial delay for reconnection in seconds
            max_reconnect_delay: Maximum delay for reconnection in seconds
        """
        # Authentication credentials
        self.user_id = user_id
        self.actid = actid
        self.susertoken = susertoken

        # Connection state
        self.ws: Optional[websockets.WebSocketClientProtocol] = None
        self.running = False
        self.connected = False
        self._manual_stop = False

        # Reconnection settings
        self.auto_reconnect = auto_reconnect
        self.reconnect_delay = reconnect_delay
        self.max_reconnect_delay = max_reconnect_delay
        self._current_reconnect_delay = reconnect_delay
        self._reconnect_task: Optional[asyncio.Task] = None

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
        if self.connected:
            return True

        self._manual_stop = False
        try:
            self.running = True
            self.logger.info(f"Connecting to Shoonya WebSocket at {self.WS_URL}...")
            self.ws = await websockets.connect(self.WS_URL)
            
            # Start background tasks
            self._receive_task = asyncio.create_task(self._receive_loop())
            
            # Wait for authentication
            self.connected = True
            self._update_last_message_time()
            
            self.logger.info("Connection established, sending authentication...")
            if await self._send_authentication():
                self._heartbeat_task = asyncio.create_task(self._heartbeat_worker())
                self._current_reconnect_delay = self.reconnect_delay # Reset backoff on success
                if self.on_open:
                    await self.on_open()
                return True
            else:
                self.logger.error("Authentication failed during initial connection")
                await self.stop()
                return False
                
        except Exception as e:
            error_msg = f"Failed to connect to Shoonya WebSocket: {str(e)}"
            self.logger.exception(error_msg)
            if self.on_error:
                await self.on_error(ShoonyaConnectionError(error_msg))
            
            # If this was an initial connect call and it failed, we don't auto-reconnect here
            # unless we want to. Usually connect() is called once.
            # But if it's part of the reconnect loop, it's handled there.
            await self._cleanup()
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
            error_msg = f"Unexpected error in WebSocket receive loop: {str(e)}"
            self.logger.exception(error_msg)
            if self.on_error:
                await self.on_error(ShoonyaError(error_msg))
        finally:
            await self._handle_disconnection()

    async def _handle_disconnection(self):
        """Handle connection loss and trigger reconnection if enabled"""
        was_connected = self.connected
        await self._cleanup()
        
        if was_connected and self.auto_reconnect and not self._manual_stop:
            self.logger.info("Connection lost unexpectedly. Triggering auto-reconnection...")
            if not self._reconnect_task or self._reconnect_task.done():
                self._reconnect_task = asyncio.create_task(self._reconnect_loop())

    async def _reconnect_loop(self):
        """Loop that attempts to reconnect with exponential backoff"""
        while self.auto_reconnect and not self._manual_stop and not self.connected:
            self.logger.info(f"Attempting to reconnect in {self._current_reconnect_delay:.1f} seconds...")
            await asyncio.sleep(self._current_reconnect_delay)
            
            if self._manual_stop:
                break
                
            success = await self.connect()
            if success:
                self.logger.info("Successfully reconnected to Shoonya WebSocket")
                break
            else:
                # Exponential backoff
                self._current_reconnect_delay = min(
                    self._current_reconnect_delay * 2, 
                    self.max_reconnect_delay
                )
                self.logger.warning("Reconnection attempt failed")

    async def disconnect(self):
        """Stop the WebSocket connection and cleanup resources"""
        self.logger.info("Disconnecting Shoonya WebSocket...")
        self._manual_stop = True
        self.auto_reconnect = False
        
        # 1. Cancel reconnection task if active
        if self._reconnect_task:
            self._reconnect_task.cancel()
            try:
                await self._reconnect_task
            except asyncio.CancelledError:
                pass
            self._reconnect_task = None

        # 2. Perform general cleanup (heartbeat, websocket, receive loop)
        await self._cleanup()
        
        self.logger.info("Shoonya WebSocket disconnected successfully")

    async def stop(self):
        """Alias for disconnect()"""
        await self.disconnect()

    async def _cleanup(self):
        """Internal cleanup of connection resources"""
        self.running = False
        self.connected = False
        
        # Stop heartbeat task
        if self._heartbeat_task:
            self._heartbeat_task.cancel()
            try:
                # We don't necessarily need to await it here if we are in a hurry,
                # but it's cleaner.
                pass
            except Exception:
                pass
            self._heartbeat_task = None
            
        # Close WebSocket connection
        if self.ws:
            try:
                await self.ws.close()
            except Exception as e:
                self.logger.debug(f"Error closing WebSocket: {e}")
            self.ws = None

        # The receive task will naturally terminate when ws is closed
        if self._receive_task:
            self._receive_task = None

    async def _handle_internal_message(self, message: str) -> bool:
        """Handle internal messages (auth, heartbeat, errors)"""
        try:
            data = json.loads(message)
            msg_type = data.get("t")

            if msg_type == self.MSG_TYPE_AUTH_ACK:
                if data.get("s") == self.AUTH_SUCCESS:
                    self.logger.info("Shoonya Authentication successful")
                else:
                    error_msg = f"Shoonya Authentication failed: {data}"
                    self.logger.error(error_msg)
                    if self.on_error:
                        await self.on_error(ShoonyaAuthError(error_msg))
                return True
            elif msg_type == self.MSG_TYPE_HEARTBEAT:
                self.logger.debug("Received heartbeat response")
                return True
            elif msg_type == "error":
                error_msg = f"Shoonya API Error: {data.get('res', data)}"
                self.logger.error(error_msg)
                if self.on_error:
                    # Check if it's a subscription error
                    if any(x in str(data).lower() for x in ["sub", "unsub", "scrip"]):
                        await self.on_error(ShoonyaSubscriptionError(error_msg))
                    else:
                        await self.on_error(ShoonyaError(error_msg))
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
                    await self._send_message({"t": self.MSG_TYPE_HEARTBEAT}, "heartbeat")
                    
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

    def _update_last_message_time(self):
        self._last_message_time = time.time()

    async def _send_message(self, message_dict: Dict[str, Any], operation_name: str) -> bool:
        if not self.ws or not self.connected:
            self.logger.warning(f"Cannot send {operation_name}: WebSocket is not connected")
            return False
        try:
            await self.ws.send(json.dumps(message_dict))
            self.logger.debug(f"Successfully sent {operation_name} message")
            return True
        except Exception as e:
            error_msg = f"Failed to send {operation_name} message: {str(e)}"
            self.logger.error(error_msg)
            if self.on_error:
                # Use specific error type for subscriptions
                if "sub" in operation_name.lower():
                    await self.on_error(ShoonyaSubscriptionError(error_msg))
                else:
                    await self.on_error(ShoonyaError(error_msg))
            return False

    # Subscription Methods
    async def subscribe_touchline(self, scrip_list: str) -> bool:
        return await self._send_message({"t": self.MSG_TYPE_TOUCHLINE_SUB, "k": scrip_list}, "touchline sub")

    async def unsubscribe_touchline(self, scrip_list: str) -> bool:
        return await self._send_message({"t": self.MSG_TYPE_TOUCHLINE_UNSUB, "k": scrip_list}, "touchline unsub")

    async def subscribe_depth(self, scrip_list: str) -> bool:
        return await self._send_message({"t": self.MSG_TYPE_DEPTH_SUB, "k": scrip_list}, "depth sub")

    async def unsubscribe_depth(self, scrip_list: str) -> bool:
        return await self._send_message({"t": self.MSG_TYPE_DEPTH_UNSUB, "k": scrip_list}, "depth unsub")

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
            "heartbeat_task_alive": not self._heartbeat_task.done()
            if self._heartbeat_task
            else False,
            "receive_task_alive": not self._receive_task.done() if self._receive_task else False,
        }
