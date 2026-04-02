# filename: app/schemas/trade.py
from pydantic import BaseModel, Field, field_validator, model_validator, ConfigDict
from typing import Literal, Optional

class TradeRequest(BaseModel):
    buy_or_sell: Literal["B", "S"] = Field(..., description="B for Buy, S for Sell")
    product_type: Literal["C", "M", "I", "H", "B"] = Field(..., description="C:CNC, M:NRML, I:MIS")
    exchange: Literal["NSE", "BSE", "NFO", "MCX", "CDS"]
    symbol: str
    quantity: int = Field(..., gt=0)
    # discloseqty: Optional[int] = 0
    order_type: Literal["LMT", "MKT", "SL-LMT", "SL-MKT", "SL-M"]
    price: float = 0.0
    trigger_price: Optional[float] = Field(
        None,
        description="Only required for stop-loss orders (SL-LMT, SL-MKT)"
    )
    # retention: Literal["DAY", "IOC"] = "DAY"
    # remarks: Optional[str] = "Order via API"

    model_config = ConfigDict(from_attributes=True)

    @field_validator("*", mode="before")
    def strip_and_reject_empty(cls, v, info):
        if isinstance(v, str):
            v = v.strip()
            if v == "":
                raise ValueError(f"Field '{info.field_name}' cannot be empty")
        return v

    @model_validator(mode="after")
    def adjust_fields_based_on_order_type(self):
        """
        Normalize price/trigger_price depending on order_type.
        """
        if self.order_type == "MKT":
            # Market orders: price=0, no trigger
            self.price = 0.0
            self.trigger_price = None

        elif self.order_type == "LMT":
            # Limit orders: must have price > 0, no trigger
            if self.price <= 0:
                raise ValueError("Price must be > 0 for limit orders")
            self.trigger_price = None

        elif self.order_type == "SL-LMT":
            # Stop-loss limit: must have both price and trigger
            if self.trigger_price is None:
                raise ValueError("Trigger price required for SL-LMT orders")
            if self.price <= 0:
                raise ValueError("Price must be > 0 for SL-LMT orders")

        elif self.order_type == "SL-MKT":
            # Stop-loss market: trigger required, price forced to 0
            if self.trigger_price is None:
                raise ValueError("Trigger price required for SL-MKT orders")
            self.price = 0.0

        elif self.order_type == "SL-M":
            # Alias handling: convert to SL-LMT with trigger=price
            self.order_type = "SL-LMT"
            if self.price <= 0:
                raise ValueError("Price must be > 0 for SL-M orders")
            self.trigger_price = self.price
            self.price = 0.0

        return self

    def to_broker_params(self) -> dict:
        """Convert schema fields into Broker API params."""
        return {
            "buy_or_sell": self.buy_or_sell,
            "product_type": self.product_type,
            "exchange": self.exchange,
            "tradingsymbol": self.symbol,
            "quantity": str(self.quantity),
            "price_type": self.order_type,
            "price": str(self.price),
            "trigger_price": str(self.trigger_price) if self.trigger_price is not None else "0",
            "discloseqty": 0,
            "retention": "DAY",
            "remarks": "Order via API",
        }

class TradeResponse(BaseModel):
    stat: str  # "Ok" or "Not_Ok"
    request_time: str
    norenordno: Optional[str] = None # Order number on success
    emsg: Optional[str] = None       # Error message on failure

    model_config = ConfigDict(from_attributes=True)