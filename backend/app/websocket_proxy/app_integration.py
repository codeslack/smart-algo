# file: app/websocket_proxy/app_integration.py


import asyncio
from typing import Dict
from fastapi import WebSocket
from contextlib import asynccontextmanager
from sqlalchemy import text

from app.core.config import settings
from app.utils.logging import log_startup_banner, get_logger
from app.core.db import engine
from app.monitoring.metrics import ws_clients, broadcast_total, send_user_total

logger = get_logger(__name__)

clients: Dict[str, Dict] = {}

async def register_client(client_id: str, websocket: WebSocket, broker: str, user_id: str):
    clients[client_id] = {
        "websocket": websocket,
        "broker": broker,
        "user_id": user_id,
    }
    logger.info(f"Registered client {client_id}")
    ws_clients.labels(broker=broker).inc()


async def unregister_client(client_id: str):
    if client_id in clients:
        broker = clients[client_id]["broker"]
        ws_clients.labels(broker=broker).dec()
        del clients[client_id]
        logger.info(f"Unregistered client {client_id}")


async def broadcast_message(message: str, broker: str | None = None):
    """
    Send a text message to all connected clients.
    If broker is provided, only send to clients of that broker.
    """
    disconnected = []
    for client_id, info in clients.items():
        if broker is None or info["broker"] == broker:
            ws: WebSocket = info["websocket"]
            try:
                await ws.send_text(message)
                logger.debug(f"Broadcasted to {client_id} ({info['broker']}): {message}")
                broadcast_total.labels(broker=info["broker"]).inc()
            except Exception as e:
                logger.error(f"Failed to send to {client_id}: {e}")
                disconnected.append(client_id)

    # Clean up any clients that failed
    for client_id in disconnected:
        await unregister_client(client_id)


async def send_to_user(user_id: str, message: str):
    """
    Send a text message to a single connected client by user_id.
    """
    disconnected = []
    for client_id, info in clients.items():
        if info["user_id"] == user_id:
            ws: WebSocket = info["websocket"]
            try:
                await ws.send_text(message)
                logger.debug(f"Sent to {client_id} ({user_id}): {message}")
                send_user_total.labels(user_id=user_id).inc()
            except Exception as e:
                logger.error(f"Failed to send to {client_id}: {e}")
                disconnected.append(client_id)

    # Clean up any clients that failed
    for client_id in disconnected:
        await unregister_client(client_id)


@asynccontextmanager
async def lifespan_handler(app):
    # Startup
    log_startup_banner(
        logger,
        title="SmartAlgo API",
        url="http://127.0.0.1:8000/docs",
        separator_char="=",
        width=60,
    )
    logger.info("🚀 SmartAlgo starting up...")
    logger.info(f"Environment: {settings.app_env}")
    logger.info(f"Debug mode: {settings.app_debug}")
    logger.info(f"Valid brokers: {settings.valid_brokers_list}")
    logger.info(f"Fernet keys loaded: {len(settings.fernet_keys_list)} keys")
    logger.info(f"Database URL: {settings.database_url}")

    # Connect DB
    retries = 5
    while retries > 0:
        try:
            async with engine.begin() as conn:
                await conn.execute(text("SELECT 1"))
                logger.info("Database engine initialized")
            break
        except Exception as e:
            retries -= 1
            logger.warning(f"Waiting for DB... {retries} retries left")
            await asyncio.sleep(2)


    yield

    # Shutdown
    await engine.dispose()
    logger.info("Database engine disposed")
    logger.info("Application shutdown: cleaning up resources")
    logger.info("SmartAlgo shutting down...")
    clients.clear()