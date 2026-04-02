# app/broker/shoonya/helpers/market_normalizer.py

"""
Shoonya Market Data Normalizer
Ensures raw Shoonya tick/quote/depth payloads are mapped into a uniform schema
for downstream caching and client consumption.
"""

from typing import Dict, Optional, Any


class MarketNormalizer:
    """Normalize Shoonya tick/quote/depth payloads into standard schema."""

    FIELD_MAP = {
        # Shoonya raw → standardized
        "ltp": "lp",       # Last traded price
        "open": "o",       # Open
        "high": "h",       # High
        "low": "l",        # Low
        "close": "c",      # Close
        "volume": "v",     # Volume
        "avg_price": "ap", # Average price
        "prev_close": "pc",# Previous close
        "last_qty": "ltq", # Last traded quantity
        "last_time": "ltt",# Last traded time
        "tbq": "tbq",      # Total buy qty
        "tsq": "tsq",      # Total sell qty
    }

    def normalize(self, raw: Dict) -> Optional[Dict]:
        """
        Normalize a raw Shoonya payload into standard schema.
        Returns None if payload is invalid or missing required fields.
        """
        if not raw or not isinstance(raw, dict):
            return None

        normalized: Dict[str, any] = {}

        # Map known fields
        for raw_key, std_key in self.FIELD_MAP.items():
            if raw_key in raw:
                normalized[std_key] = raw[raw_key]

        # Preserve token/symbol if present
        if "token" in raw:
            normalized["token"] = raw["token"]
        elif "symbol" in raw:
            normalized["token"] = raw["symbol"]

        # Preserve exchange if present
        if "exchange" in raw:
            normalized["exchange"] = raw["exchange"]

        return normalized if normalized else None