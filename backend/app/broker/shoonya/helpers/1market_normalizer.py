# app/broker/shoonya/helpers/market_normalizer.py

from typing import Any, Dict, Optional, List
from pydantic import BaseModel, ConfigDict, Field

from app.broker.shoonya.config import Config
from app.utils.safe_types import SafeFloat, SafeInt

model_config = ConfigDict(populate_by_name=True, extra="ignore")

# ----------------------------
# LTP
# ----------------------------
class LTPResponse(BaseModel):
    mode: int = Config.MODE_LTP
    ltp: Optional[SafeFloat] = Field(None, alias="lp")
    shoonya_timestamp: Optional[SafeInt] = Field(None, alias="ltt")

    model_config = model_config


class LTPNormalizer:
    def __call__(self, data: Dict[str, Any], symbol: str, exchange: str) -> Dict[str, Any]:
        normalized = LTPResponse(**data).model_dump(exclude_none=True)
        normalized["symbol"] = symbol
        normalized["exchange"] = exchange
        return normalized


# ----------------------------
# Quote
# ----------------------------
class QuoteResponse(BaseModel):
    mode: int = Config.MODE_QUOTE

    ltp: Optional[SafeFloat] = Field(None, alias="lp")
    volume: Optional[SafeInt] = Field(None, alias="v")
    open: Optional[SafeFloat] = Field(None, alias="o")
    high: Optional[SafeFloat] = Field(None, alias="h")
    low: Optional[SafeFloat] = Field(None, alias="l")
    close: Optional[SafeFloat] = Field(None, alias="c")
    average_price: Optional[SafeFloat] = Field(None, alias="ap")
    percent_change: Optional[SafeFloat] = Field(None, alias="pc")
    last_quantity: Optional[SafeInt] = Field(None, alias="ltq")
    last_trade_time: Optional[str] = Field(None, alias="ltt")
    shoonya_timestamp: Optional[SafeInt] = Field(None, alias="ltt")

    model_config = model_config


class QuoteNormalizer:
    def __call__(self, data: Dict[str, Any], symbol: str, exchange: str) -> Dict[str, Any]:
        normalized = QuoteResponse(**data).model_dump(exclude_none=True)
        normalized["symbol"] = symbol
        normalized["exchange"] = exchange
        return normalized


# ----------------------------
# Depth
# ----------------------------
class DepthLevel(BaseModel):
    price: Optional[SafeFloat] = None
    quantity: Optional[SafeInt] = None
    orders: Optional[SafeInt] = None


class DepthResponse(QuoteResponse):
    mode: int = Config.MODE_DEPTH
    total_buy_quantity: Optional[SafeInt] = Field(None, alias="tbq")
    total_sell_quantity: Optional[SafeInt] = Field(None, alias="tsq")
    upper_circuit: Optional[SafeFloat] = Field(None, alias="uc")
    lower_circuit: Optional[SafeFloat] = Field(None, alias="lc")
    high_52_week: Optional[SafeFloat] = Field(None, alias="52h")
    low_52_week: Optional[SafeFloat] = Field(None, alias="52l")
    total_traded_value: Optional[SafeInt] = Field(None, alias="toi")
    depth: Optional[Dict[str, List[DepthLevel]]] = None
    depth_level: Optional[SafeInt] = None

    model_config = model_config


class DepthNormalizer:
    def __call__(self, data: Dict[str, Any], symbol: str, exchange: str) -> Dict[str, Any]:
        normalized = DepthResponse(**data).model_dump(exclude_none=True)
        normalized["symbol"] = symbol
        normalized["exchange"] = exchange
        return normalized