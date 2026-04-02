# file: app/monitor.py

import asyncio
from app.utils.logging import logging
from app.websocket_proxy import broker_factory

logger = logging.getLogger(__name__)


async def log_pools_periodically(interval: int = 10):
    """
    Periodically log broker pool stats for monitoring.
    Uses broker_factory.get_pool_stats() instead of internal attributes.
    """
    while True:
        try:
            pool_stats = broker_factory.get_pool_stats()

            summary = {
                "total_pools": len(pool_stats),
                "total_connections": sum(
                    stats.get("active_connections", 0) for stats in pool_stats.values()
                ),
                "brokers": list(pool_stats.keys()),
            }

            logger.info("Broker summary: %s", summary)
            logger.info("Broker pools: %s", pool_stats)

        except Exception as e:
            logger.error("Error logging pool stats: %s", e)

        await asyncio.sleep(interval)        