# app/main.py


from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from app.core.config import settings

from app.websocket_proxy.app_integration import (
    register_client,
    unregister_client,
    lifespan_handler,
    broadcast_message,
    send_to_user,
    clients, # IMPORT the shared dictionary
)

from app.websocket_proxy.broker_factory import get_pool_stats

# Import monitoring
from app.monitoring.metrics import metrics_router, init_metrics, update_pool_metrics
from app.utils.logging import setup_logging, get_logger

setup_logging()
logger = get_logger(__name__)

# Create FastAPI app with proper lifespan context manager
app = FastAPI(lifespan=lifespan_handler)

# Mount Prometheus metrics endpoint
app.include_router(metrics_router)

# Add HTTP metrics middleware
init_metrics(app)

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    broker = websocket.query_params.get("broker")
    user_id = websocket.query_params.get("user_id")

    if not broker or not user_id:
        await websocket.close(code=1008)
        return

    # Check for duplicates in the SHARED dictionary
    for info in clients.values():
        if info.get("broker") == broker and info.get("user_id") == user_id:
            logger.debug(f"Duplicate found for {broker}:{user_id}. Rejecting.")
            # Rejection BEFORE accept() triggers RuntimeError in TestClient
            await websocket.close(code=1008)
            return

    await websocket.accept()
    client_id = f"{broker}:{user_id}:{id(websocket)}"
    
    try:
        await register_client(client_id, websocket, broker, user_id)
        while True:
            msg = await websocket.receive_text()
            await websocket.send_text(msg)
    except WebSocketDisconnect:
        pass
    finally:
        await unregister_client(client_id)

        

@app.post("/broadcast")
async def broadcast(payload: dict):
    msg = payload.get("message", "")
    broker = payload.get("broker")  # optional
    await broadcast_message(msg, broker=broker)
    return {"status": "sent", "message": msg, "broker": broker or "all"}


@app.post("/send/{user_id}")
async def send_user(user_id: str, payload: dict):
    msg = payload.get("message", "")
    await send_to_user(user_id, msg)
    return {"status": "sent", "message": msg, "user_id": user_id}


@app.get("/monitor")
async def monitor():
    stats = get_pool_stats()
    brokers = []
    for pool in stats.get("brokers", []):
        update_pool_metrics(pool)
        brokers.append(pool.get_stats())  # convert to dict
    return {"brokers": brokers}

@app.get("/")
def root():
    return {"status": "ok", "msg": "Backend running..."}    




@app.on_event("startup")
async def startup_event():
    print("🚀 SmartAlgo starting up...")
    print(f"Environment: {settings.app_env}")
    print(f"Debug mode: {settings.app_debug}")
    print(f"Valid brokers: {settings.valid_brokers_list}")
    print(f"Fernet keys loaded: {len(settings.fernet_keys_list)} keys")
    print(f"Database URL: {settings.database_url}")