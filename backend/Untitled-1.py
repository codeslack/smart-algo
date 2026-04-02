
# SmartAlgo/app/websocket_proxy/manager.py
from app.broker import get_broker
from app.db import get_user_session

async def handle_ws(websocket, user_id: str):
    # 1. Validate auth_session
    session = get_user_session(user_id)
    if not session:
        await websocket.close(code=1008)
        return

    broker_name = session.broker
    creds = session.broker_credentials

    # 2. Get broker adapter
    broker = get_broker(broker_name)

    # 3. Login automatically
    broker.login(creds)

    # 4. Subscribe to default feeds
    broker.subscribe(session.default_symbols, callback=lambda tick: websocket.send_text(tick))

# SmartAlgo/app/websocket_proxy/manager.py
from app.broker import get_broker
from app.fake_users import FAKE_USERS

async def handle_ws(websocket, user_id: str):
    # Lookup fake user
    session = FAKE_USERS.get(user_id)
    if not session:
        await websocket.close(code=1008)
        return

    broker_name = session["broker"]
    creds = session["credentials"]
    symbols = session["default_symbols"]

    broker = get_broker(broker_name)
    broker.login(creds)

    # Subscribe and forward ticks
    def callback(tick):
        asyncio.create_task(websocket.send_text(str(tick)))

    broker.subscribe(symbols, callback)    