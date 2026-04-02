#app/schemas/broker.py

from pydantic import BaseModel, ConfigDict, Field, field_validator
from datetime import datetime
from typing import Any, Optional, Literal, Dict

# Input schema: used when client submits credentials
class BrokerCredentialsCreate(BaseModel):
    # broker_userid: str = Field(alias="userid")
    # password: str = Field(alias="password")
    # api_key: str = Field(alias="apikey")
    # vendor_code: str = Field(alias="apikey")
    # totp_secret: str = Field(alias="totp")
    # imei: str = Field(alias="apikey")

    # Map the fields coming from your frontend/input
    userid: str
    apikey: str
    password: Optional[str] = None
    pin: Optional[str] = None
    totp: Optional[str] = None
    
    # If you still need the other fields but they aren't in this specific request:
    broker_userid: Optional[str] = None
    api_key: Optional[str] = None
    vendor_code: Optional[str] = None
    totp_secret: Optional[str] = None
    imei: Optional[str] = None
    broker_name: Optional[str] = None

    model_config = ConfigDict(from_attributes=True) # ✅ new name in Pydantic v2

    # Global validator for all fields
    @field_validator("*", mode="before")
    def strip_and_reject_empty(cls, v, info):
        if isinstance(v, str):
            v = v.strip()
            if v == "":
                # info.field_name gives you the current field name
                # raise ValueError("Empty strings are not allowed")
                raise ValueError(f"The {info.field_name} cannot be empty")
        return v

# Output schema: safe response back to client
class BrokerCredentialsOut(BaseModel):
    id: int | None = None
    user_id: int
    broker_userid: str
    password: str
    api_key: str
    vendor_code: str
    totp_secret: str
    imei: str

    model_config = ConfigDict(from_attributes=True) # ✅ new name in Pydantic v2

    # Global validator for all fields
    @field_validator("*", mode="before")
    def strip_and_reject_empty(cls, v, info):
        if isinstance(v, str):
            v = v.strip()
            if v == "":
                # info.field_name gives you the current field name
                # raise ValueError("Empty strings are not allowed")
                raise ValueError(f"The {info.field_name} cannot be empty")
        return v

class BrokerSessionOut(BaseModel):
    id: int | None = None
    user_id: int
    broker_userid: str
    password: str
    session_token: str
    expires_at: datetime

    model_config = ConfigDict(from_attributes=True) # ✅ new name in Pydantic v2

class QuoteRequest(BaseModel):
    symbol: str

    model_config = ConfigDict(from_attributes=True) # ✅ new name in Pydantic v2

class QuoteResponse(BaseModel):
    stat: str
    data: Dict[str, Any]

    model_config = ConfigDict(from_attributes=True) # ✅ new name in Pydantic v2

class OrderRequest(BaseModel):
    buy_or_sell: str
    product_type: str
    exchange: str
    trading_symbol: str
    quantity: int
    price_type: str
    price: float | None = None

    model_config = ConfigDict(from_attributes=True) # ✅ new name in Pydantic v2