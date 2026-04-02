# file: app/websocket_proxy/broker_factory.py


import importlib
from typing import Optional, Dict, Tuple, Type

from app.websocket_proxy.base_adapter import BaseBrokerWebSocketAdapter
from app.websocket_proxy.pooled_adapter_wrapper import PooledAdapterWrapper
from app.utils.logging import get_logger

logger = get_logger(__name__)

_registered_adapters: Dict[str, Type[BaseBrokerWebSocketAdapter]] = {}
_registered_wrappers: Dict[Tuple[str, str], PooledAdapterWrapper] = {}


def register_adapter(name: str, adapter_cls: Type[BaseBrokerWebSocketAdapter]):
    _registered_adapters[name.lower()] = adapter_cls
    logger.info("Registered broker adapter: %s", name)


def _get_adapter_class(name: str) -> Type[BaseBrokerWebSocketAdapter]:
    name = name.lower()
    if name in _registered_adapters:
        return _registered_adapters[name]

    module = f"app.broker.{name}.streaming.{name}_adapter"
    cls = f"{name.title().replace('_', '')}WebSocketAdapter"
    try:
        mod = importlib.import_module(module)
        adapter_cls = getattr(mod, cls)
        register_adapter(name, adapter_cls)
        return adapter_cls
    except Exception as e:
        logger.error("Adapter load failed for %s: %s", name, e)
        raise ValueError(f"Unsupported broker '{name}'")


def create_broker_adapter(
    name: str,
    user_id: str,
    max_symbols_per_connection: Optional[int] = None,
    max_connections: Optional[int] = None,
) -> PooledAdapterWrapper:
    key = (name.lower(), user_id)
    if key not in _registered_wrappers:
        adapter_cls = _get_adapter_class(name)
        _registered_wrappers[key] = PooledAdapterWrapper(
            adapter_cls,
            broker_name=name,
            max_symbols_per_connection=max_symbols_per_connection,
            max_connections=max_connections,
        )
    return _registered_wrappers[key]


def get_pool_stats() -> Dict[str, dict]:
    return {f"{b}:{u}": w.get_stats() for (b, u), w in _registered_wrappers.items()}


async def cleanup_all_pools():
    for key, wrapper in list(_registered_wrappers.items()):
        try:
            await wrapper.disconnect()
            del _registered_wrappers[key]
        except Exception as e:
            logger.warning("Cleanup error for %s: %s", key, e)