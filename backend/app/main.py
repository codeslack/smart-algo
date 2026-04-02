# filename: app/main.py


from fastapi import FastAPI, Depends, WebSocket, WebSocketDisconnect, HTTPException
from pydantic import BaseModel

from app.models.user import User
from app.core.config import settings
from app.core.security import get_current_user
from app.core.middleware import JWTExpiryMiddleware

from app.websocket_proxy.app_integration import (
    register_client,
    unregister_client,
    lifespan_handler,
    broadcast_message,
    send_to_user,
    clients,
)
from app.websocket_proxy.broker_factory import get_pool_stats
from app.websocket_proxy.message_handler import handle_incoming_message

from app.monitoring.metrics import metrics_router, init_metrics, update_pool_metrics
from app.utils.logging import setup_logging, get_logger

# Import API routers
from app.api.routes import users, auth, admin

setup_logging()
logger = get_logger(__name__)

# Create FastAPI app with proper lifespan context manager
app = FastAPI(
    title="SmartAlgo API",
    debug=settings.app_debug,
    lifespan=lifespan_handler,
    version="0.1.0",
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
)

# Middleware
app.add_middleware(JWTExpiryMiddleware)

# Monitoring
app.include_router(metrics_router)
init_metrics(app)

# Routers
app.include_router(users.router, prefix="/api", tags=["users"])
app.include_router(auth.router, prefix="/api", tags=["auth"])
app.include_router(admin.router, prefix="/api", tags=["admin"])
# app.include_router(auth_sessions.router, prefix="/api", tags=["auth-sessions"])
# app.include_router(broker_accounts.router, prefix="/api", tags=["broker-accounts"])


# ---- WebSocket ----
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    broker = websocket.query_params.get("broker")
    user_id = websocket.query_params.get("user_id")

    if not broker or not user_id:
        await websocket.close(code=1008)
        return

    # Prevent duplicate connections
    for info in clients.values():
        if info.get("broker") == broker and info.get("user_id") == user_id:
            logger.debug("Duplicate connection for %s:%s rejected", broker, user_id)
            await websocket.close(code=1008)
            return

    await websocket.accept()
    client_id = f"{broker}:{user_id}:{id(websocket)}"

    try:
        await register_client(client_id, websocket, broker, user_id)
        while True:
            raw_msg = await websocket.receive_text()
            response = await handle_incoming_message(client_id, raw_msg)
            await websocket.send_json(response)
    except WebSocketDisconnect:
        logger.info("WebSocket disconnected: %s", client_id)
    except Exception as e:
        logger.error("WebSocket error for %s: %s", client_id, e)
    finally:
        await unregister_client(client_id)


# ---- API Models ----
class BroadcastRequest(BaseModel):
    message: str
    broker: str | None = None

class SendRequest(BaseModel):
    message: str


# ---- API Endpoints ----
@app.get("/api/me")
async def read_me(current_user: User = Depends(get_current_user)):
    return {
        "id": current_user.id,
        "username": current_user.username,
        "email": current_user.email,
    }


@app.post("/broadcast")
async def broadcast(payload: BroadcastRequest, current_user: User = Depends(get_current_user)):
    if not getattr(current_user, "is_admin", False):
        raise HTTPException(status_code=403, detail="Forbidden")
    await broadcast_message(payload.message, broker=payload.broker)
    return {"status": "sent", "message": payload.message, "broker": payload.broker or "all"}


@app.post("/send/{user_id}")
async def send_user(user_id: str, payload: SendRequest, current_user: User = Depends(get_current_user)):
    if not getattr(current_user, "is_admin", False):
        raise HTTPException(status_code=403, detail="Forbidden")
    await send_to_user(user_id, payload.message)
    return {"status": "sent", "message": payload.message, "user_id": user_id}


@app.get("/monitor")
async def monitor():
    stats = get_pool_stats()
    brokers = []
    for pool in stats.values():
        update_pool_metrics(pool)
        brokers.append(pool)
    return {"brokers": brokers}


@app.get("/api/health")
def health():
    return {"status": "healthy"}


@app.get("/api/news")
def news():
    return {"status": "ok", "msg": "Good News..."}

