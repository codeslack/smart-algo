# filename: app/schemas/order.py


from pydantic import BaseModel, Field, ConfigDict
from typing import Optional

class OrderRequest(BaseModel):
    broker: str = Field(..., description="Broker name, e.g. 'shoonya'")
    symbol: str = Field(..., description="Trading symbol, e.g. 'NIFTY'")
    side: str = Field(..., pattern="^(BUY|SELL)$", description="Order side: BUY or SELL")
    qty: int = Field(..., gt=0, description="Quantity of shares/contracts")
    order_type: str = Field(..., pattern="^(MARKET|LIMIT)$", description="Order type")
    price: Optional[float] = Field(None, description="Price for LIMIT orders")
    product: str = Field(..., description="Product type, e.g. 'MIS', 'CNC'")
    validity: str = Field("DAY", description="Order validity, e.g. 'DAY', 'IOC'")
    user_id: Optional[str] = Field(None, description="App user ID (not broker UID)")

    model_config = ConfigDict(from_attributes=True)
