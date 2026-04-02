from app.schemas.order import OrderRequest
import json
from app.websocket_proxy.broker_factory import create_broker_adapter
from app.utils.logging import get_logger

logger = get_logger(__name__)

async def handle_incoming_message(client_id: str, raw_msg: str):
    try:
        msg = json.loads(raw_msg)
    except json.JSONDecodeError:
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
        if hasattr(conn, "place_order"):
            result = await conn.place_order(order_req.dict())
            return {"status": "order_placed", "result": result}
        else:
            return {"error": "Order placement not supported for this broker"}


    elif action == "ping":
        return {"status": "pong"}

    return {"error": "Unknown action"}
