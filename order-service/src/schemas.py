from datetime import datetime

from pydantic import BaseModel, Field


class OrderItem(BaseModel):
    sku: str = Field(min_length=1, max_length=64)
    quantity: int = Field(gt=0, le=1000)


class CreateOrderRequest(BaseModel):
    user_id: str = Field(min_length=36, max_length=36)
    items: list[OrderItem] = Field(min_length=1)


class CreateOrderResponse(BaseModel):
    order_id: str
    status: str


class OrderResponse(BaseModel):
    order_id: str
    status: str
    items: list[OrderItem]
    created_at: datetime
    updated_at: datetime
