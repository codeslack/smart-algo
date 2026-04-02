# file: app/websocket_proxy/message_handler.py


import json

from app.schemas.order import OrderRequest
from app.websocket_proxy.broker_factory import create_broker_adapter
from app.utils.logging import get_logger

logger = get_logger(__name__)

async def handle_incoming_message(client_id: str, raw_msg: str):
    """
    Route incoming WebSocket messages to the appropriate broker adapter.
    Expected JSON format:
    {
        "action": "subscribe" | "unsubscribe" | "order" | "ping",
        "broker": "shoonya",
        "symbol": "NIFTY",
        "order": { ... }   # optional payload for order placement
    }
    """
    try:
        msg = json.loads(raw_msg)
    except json.JSONDecodeError:
        logger.warning("[%s] Invalid JSON: %s", client_id, raw_msg)
        return {"error": "Invalid JSON"}

    action = msg.get("action")
    broker = msg.get("broker")
    symbol = msg.get("symbol")
    order = msg.get("order")
    user_id = msg.get("user_id", "system")

    wrapper = create_broker_adapter(broker, user_id)
    if not wrapper:
        return {"error": f"Broker {broker} not available"}

    if action == "subscribe" and symbol:
        wrapper.subscribe(symbol, lambda tick: logger.debug("%s:%s %s", broker, symbol, tick))
        return {"status": "subscribed", "symbol": symbol}

    elif action == "unsubscribe" and symbol:
        wrapper.unsubscribe(symbol)
        return {"status": "unsubscribed", "symbol": symbol}

    elif action == "order" and order:
        try:
            order_req = OrderRequest(**order)
        except Exception as e:
            return {"error": f"Invalid order payload: {e}"}

        conn = wrapper.pool.get_or_create_connection()
        try:
            result = await conn.place_order(order_req)
            return {"status": "order_placed", "result": result}
        except NotImplementedError:
            return {"error": "Order placement not supported for this broker"}    

    elif action == "ping":
        return {"status": "pong"}

    return {"error": "Unknown action"}

