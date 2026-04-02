
# file: app/websocket_proxy/__init__.py


from app.utils.logging import get_logger

# Core classes
from .base_adapter import (
    BaseBrokerWebSocketAdapter,
    ENABLE_CONNECTION_POOLING,
    MAX_SYMBOLS_PER_WEBSOCKET,
    MAX_WEBSOCKET_CONNECTIONS,
)
from .broker_factory import (
    cleanup_all_pools,
    create_broker_adapter,
    get_pool_stats,
    register_adapter,
)
from .connection_pool import ConnectionPool
from .server import WebSocketProxy

# Set up logger
logger = get_logger(__name__)

# Import broker adapters (mock + live)
from app.broker.mock.streaming.mock_adapter import MockWebSocketAdapter
from app.broker.shoonya.streaming.shoonya_adapter import ShoonyaWebSocketAdapter
# from app.broker.angel.streaming.angel_adapter import AngelWebSocketAdapter
# from app.broker.zerodha.streaming.zerodha_adapter import ZerodhaWebSocketAdapter

# Register adapters
register_adapter("mock", MockWebSocketAdapter)
register_adapter("shoonya", ShoonyaWebSocketAdapter)
# register_adapter("angel", AngelWebSocketAdapter)
# register_adapter("zerodha", ZerodhaWebSocketAdapter)

__all__ = [
    # Core classes
    "WebSocketProxy",
    "register_adapter",
    "create_broker_adapter",

    # Base adapter
    "BaseBrokerWebSocketAdapter",

    # Connection pooling
    "ConnectionPool",
    "get_pool_stats",
    "cleanup_all_pools",

    # Configuration constants
    "MAX_SYMBOLS_PER_WEBSOCKET",
    "MAX_WEBSOCKET_CONNECTIONS",
    "ENABLE_CONNECTION_POOLING",

    # Broker adapters
    "MockWebSocketAdapter",
    "ShoonyaWebSocketAdapter",
    # "AngelWebSocketAdapter",
    # "ZerodhaWebSocketAdapter",
]

