# file: app/broker/shoonya/helpers/market_data_cache.py

import logging
import asyncio
from typing import Any, Dict, Optional, Set


class MarketDataCache:
    """Asynchronous cache for market data with completeness tracking."""

    BASIC_FIELDS: list[str] = [
        "lp",
        "o",
        "h",
        "l",
        "c",
        "v",
        "ap",
        "pc",
        "ltq",
        "ltt",
        "tbq",
        "tsq",
    ]
    OHLC_FIELDS: set[str] = {"o", "h", "l", "c", "ap"}

    def __init__(self) -> None:
        self._cache: Dict[str, Dict[str, Any]] = {}
        self._initialized_tokens: Set[str] = set()
        self._lock = asyncio.Lock()
        self.logger = logging.getLogger("market_data_cache")

    async def get(self, token: str) -> Dict[str, Any]:
        """Return a copy of cached data for a token."""
        async with self._lock:
            return self._cache.get(token, {}).copy()

    async def update(self, token: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Merge new data into cache and return the updated snapshot."""
        async with self._lock:
            cached = self._cache.get(token, {})
            merged = self._merge_data(cached, data)
            self._cache[token] = merged

            if token not in self._initialized_tokens:
                self._initialized_tokens.add(token)
                self._log_cache_initialization(token, merged)

            return merged.copy()

    async def clear(self, token: Optional[str] = None) -> None:
        """Clear cache for a specific token or all tokens."""
        async with self._lock:
            if token:
                self._cache.pop(token, None)
                self._initialized_tokens.discard(token)
                self.logger.info(f"Cleared cache for token {token}")
            else:
                size = len(self._cache)
                self._cache.clear()
                self._initialized_tokens.clear()
                self.logger.info(f"Cleared all cached market data ({size} tokens)")

    async def get_stats(self) -> Dict[str, Any]:
        """Return cache statistics."""
        async with self._lock:
            return {
                "total_tokens": len(self._cache),
                "initialized_tokens": len(self._initialized_tokens),
                "tokens": list(self._cache.keys()),
            }

    def is_complete(self, token: str, threshold: float = 0.8) -> bool:
        """
        Check if cached data for a token is complete enough.
        Completeness is measured by presence of BASIC_FIELDS.
        """
        data = self._cache.get(token, {})
        if not data:
            return False
        present = sum(
            1
            for field in self.BASIC_FIELDS
            if field in data and not self._is_zero(data[field])
        )
        return present / len(self.BASIC_FIELDS) >= threshold

    def _merge_data(
        self, cached: Dict[str, Any], new: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Merge new tick data into cached snapshot with OHLC zero-skip logic."""
        merged = cached.copy()
        for key, value in new.items():
            if key in self.OHLC_FIELDS and self._is_zero(value):
                cached_val = cached.get(key)
                if cached_val is not None and not self._is_zero(cached_val):
                    continue
            merged[key] = value
        # Fill missing fields from cached
        for key, value in cached.items():
            if key not in new:
                merged[key] = value
        return merged

    @staticmethod
    def _is_zero(value: Any) -> bool:
        """Return True if value is effectively zero or empty."""
        return value in (None, "", "0", 0, "0.0", 0.0)

    def _log_cache_initialization(self, token: str, data: Dict[str, Any]) -> None:
        """Log cache initialization completeness."""
        present_fields = sum(
            1
            for field in self.BASIC_FIELDS
            if field in data and not self._is_zero(data[field])
        )
        completeness = present_fields / len(self.BASIC_FIELDS)
        self.logger.info(
            f"Init cache: {token} | {present_fields}/{len(self.BASIC_FIELDS)} fields ({completeness:.1%})"
        )
