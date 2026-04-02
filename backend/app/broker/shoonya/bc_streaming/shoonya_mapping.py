"""
Shoonya-specific mapping utilities - FastAPI Native Implementation
"""

from typing import Dict, List, Optional
from pydantic import BaseModel, ConfigDict


# --- Schemas (FastAPI/Pydantic models for response validation) ---

class ShoonyaCapabilitiesSchema(BaseModel):
    """Schema for API responses and validation"""
    model_config = ConfigDict(frozen=True)
    
    supported_modes: List[int]
    supported_depth_levels: List[int]
    max_subscriptions: int
    max_instruments_per_request: int


# --- Business Logic ---

class ShoonyaExchangeMapper:
    """Maps between OpenAlgo exchange names and Shoonya exchange codes"""

    _EXCHANGE_MAP = {
        "NSE": "NSE",
        "BSE": "BSE",
        "NFO": "NFO",
        "BFO": "BFO",
        "MCX": "MCX",
        "CDS": "CDS",
        "NSE_INDEX": "NSE",
        "BSE_INDEX": "BSE",
    }

    _REVERSE_MAP = {v: k for k, v in _EXCHANGE_MAP.items()}

    @classmethod
    def to_shoonya(cls, oa_exchange: str) -> Optional[str]:
        """Convert OpenAlgo exchange to Shoonya format"""
        return cls._EXCHANGE_MAP.get(oa_exchange.upper())

    @classmethod
    def to_oa(cls, shoonya_exchange: str) -> Optional[str]:
        """Convert Shoonya exchange to OpenAlgo format"""
        return cls._REVERSE_MAP.get(shoonya_exchange.upper())


class ShoonyaCapabilityRegistry:
    """Registry for Shoonya-specific capabilities and limits"""

    MODES = {1, 2, 3}  # LTP, Quote, Depth
    DEPTH_LEVELS = {5}
    MAX_SUBS = 5000
    MAX_PER_REQ = 50

    @classmethod
    def is_mode_supported(cls, mode: int) -> bool:
        return mode in cls.MODES

    @classmethod
    def get_capabilities(cls) -> ShoonyaCapabilitiesSchema:
        """Returns capabilities as a Pydantic model for FastAPI serialization"""
        return ShoonyaCapabilitiesSchema(
            supported_modes=list(cls.MODES),
            supported_depth_levels=list(cls.DEPTH_LEVELS),
            max_subscriptions=cls.MAX_SUBS,
            max_instruments_per_request=cls.MAX_PER_REQ
        )

# --- FastAPI Integration Example ---
"""
from fastapi import FastAPI, HTTPException

app = FastAPI()

@app.get("/meta/capabilities", response_model=ShoonyaCapabilitiesSchema)
async def get_shoonya_meta():
    return ShoonyaCapabilityRegistry.get_capabilities()

@app.get("/meta/exchange/{oa_code}")
async def convert_exchange(oa_code: str):
    shoonya_code = ShoonyaExchangeMapper.to_shoonya(oa_code)
    if not shoonya_code:
        raise HTTPException(status_code=404, detail="Exchange mapping not found")
    return {"shoonya_exchange": shoonya_code}
"""
