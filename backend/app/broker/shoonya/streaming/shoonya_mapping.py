# app/broker/shoonya/streaming/shoonya_mapping.py

"""
Shoonya-specific mapping utilities - FastAPI Native Implementation
"""

from typing import Dict, List, Optional
from pydantic import BaseModel, ConfigDict


class ShoonyaCapabilitiesSchema(BaseModel):
    """Schema for Shoonya API capabilities and validation."""
    model_config = ConfigDict(frozen=True)

    supported_modes: List[int]
    supported_depth_levels: List[int]
    max_subscriptions: int
    max_instruments_per_request: int


# --- Business Logic ---

class ShoonyaExchangeMapper:
    """Maps between SmartAlgo exchange names and Shoonya exchange codes."""

    _EXCHANGE_MAP: Dict[str, str] = {
        "NSE": "NSE",
        "BSE": "BSE",
        "NFO": "NFO",
        "BFO": "BFO",
        "MCX": "MCX",
        "CDS": "CDS",
        "NSE_INDEX": "NSE",
        "BSE_INDEX": "BSE",
    }

    _REVERSE_MAP: Dict[str, str] = {v: k for k, v in _EXCHANGE_MAP.items()}

    @classmethod
    def to_shoonya(cls, oa_exchange: Optional[str]) -> Optional[str]:
        """Convert SmartAlgo exchange to Shoonya format."""
        if not oa_exchange:
            return None
        return cls._EXCHANGE_MAP.get(oa_exchange.upper())

    @classmethod
    def to_oa(cls, shoonya_exchange: Optional[str]) -> Optional[str]:
        """Convert Shoonya exchange to SmartAlgo format."""
        if not shoonya_exchange:
            return None
        return cls._REVERSE_MAP.get(shoonya_exchange.upper())


class ShoonyaCapabilityRegistry:
    """Registry for Shoonya-specific capabilities and limits."""

    MODES = {1, 2, 3}  # 1=LTP, 2=Quote, 3=Depth
    DEPTH_LEVELS = {5}
    MAX_SUBS = 5000
    MAX_PER_REQ = 50

    @classmethod
    def is_mode_supported(cls, mode: int) -> bool:
        """Check if a subscription mode is supported."""
        return mode in cls.MODES

    @classmethod
    def get_capabilities(cls) -> ShoonyaCapabilitiesSchema:
        """Return capabilities as a Pydantic model for FastAPI serialization."""
        return ShoonyaCapabilitiesSchema(
            supported_modes=sorted(cls.MODES),
            supported_depth_levels=sorted(cls.DEPTH_LEVELS),
            max_subscriptions=cls.MAX_SUBS,
            max_instruments_per_request=cls.MAX_PER_REQ,
        )