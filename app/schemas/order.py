"""
Pydantic schemas for Orders.
Need:
- OrderCreate: customer_id (str), total_amount (decimal), status optional
- OrderRead: id, customer_id, total_amount, status, created_at
Use pydantic v2.
"""
from pydantic import BaseModel, Field
from datetime import datetime
from decimal import Decimal
from typing import Optional

from app.models.order import OrderStatus


class OrderCreate(BaseModel):
    customer_id: str = Field(..., description="ID of the customer placing the order")
    total_amount: Decimal = Field(..., description="Total amount for the order")
    status: Optional[OrderStatus] = Field(OrderStatus.pending, description="Status of the order (default: pending)")

class OrderRead(BaseModel):
    id: int = Field(..., description="Unique identifier for the order")
    customer_id: str = Field(..., description="ID of the customer placing the order")
    total_amount: Decimal = Field(..., description="Total amount for the order")
    status: str = Field(..., description="Status of the order")
    created_at: datetime = Field(..., description="Timestamp when the order was created")

    class Config:
        from_attributes = True  # Enable compatibility with SQLAlchemy query results

# Pagination response for listing orders:
# GET /orders?page=1&limit=10 returns:
# {
#   "items": [OrderRead...],
#   "page": 1,
#   "limit": 10,
#   "total": 123,
#   "pages": 13
# }
# Use Pydantic v2 model_config from_attributes.
class OrderListResponse(BaseModel):
    items: list[OrderRead] = Field(..., description="List of orders for the current page")
    page: int = Field(..., description="Current page number")
    limit: int = Field(..., description="Number of items per page")
    total: int = Field(..., description="Total number of orders")
    pages: int = Field(..., description="Total number of pages")

    class Config:
        from_attributes = True  # Enable compatibility with SQLAlchemy query results
