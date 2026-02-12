"""
Pydantic schemas for Orders.
Need:
- OrderCreate: customer_id (str), total_amount (decimal), status optional
- OrderRead: id, customer_id, total_amount, status, created_at
- OrderFilterParams: Query parameters for filtering and pagination
- PaginatedOrderResponse: Response wrapper with pagination metadata
Use pydantic v2.
"""

from datetime import datetime
from decimal import Decimal
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models.order import OrderStatus


class OrderCreate(BaseModel):
    customer_id: str = Field(..., description="ID of the customer placing the order")
    total_amount: Decimal = Field(..., description="Total amount for the order")
    status: Optional[OrderStatus] = Field(
        OrderStatus.pending, description="Status of the order (default: pending)"
    )


class OrderRead(BaseModel):
    id: int = Field(..., description="Unique identifier for the order")
    customer_id: str = Field(..., description="ID of the customer placing the order")
    total_amount: Decimal = Field(..., description="Total amount for the order")
    status: str = Field(..., description="Status of the order")
    created_at: datetime = Field(
        ..., description="Timestamp when the order was created"
    )

    model_config = ConfigDict(from_attributes=True)


class OrderFilterParams(BaseModel):
    """Query parameters for filtering and paginating orders."""

    # Pagination
    page: int = Field(default=1, ge=1, description="Page number (starts at 1)")
    limit: int = Field(default=10, ge=1, le=100, description="Items per page (max 100)")

    # Filtering
    status: Optional[OrderStatus] = Field(None, description="Filter by order status")
    created_after: Optional[datetime] = Field(
        None, description="Filter orders created after this date (inclusive)"
    )
    created_before: Optional[datetime] = Field(
        None, description="Filter orders created before this date (inclusive)"
    )
    min_amount: Optional[Decimal] = Field(
        None, ge=0, description="Minimum total amount (inclusive)"
    )
    max_amount: Optional[Decimal] = Field(
        None, ge=0, description="Maximum total amount (inclusive)"
    )

    @model_validator(mode="after")
    def validate_date_range(self) -> "OrderFilterParams":
        """Validate that created_after is before created_before."""
        if self.created_after and self.created_before:
            if self.created_after > self.created_before:
                raise ValueError("created_after must be before created_before")
        return self

    @model_validator(mode="after")
    def validate_amount_range(self) -> "OrderFilterParams":
        """Validate that min_amount is less than or equal to max_amount."""
        if self.min_amount is not None and self.max_amount is not None:
            if self.min_amount > self.max_amount:
                raise ValueError("min_amount must be less than or equal to max_amount")
        return self


class PaginatedOrderResponse(BaseModel):
    """Paginated response wrapper for orders list."""

    items: List[OrderRead] = Field(..., description="List of orders for current page")
    total: int = Field(..., description="Total number of orders matching filters")
    page: int = Field(..., description="Current page number")
    limit: int = Field(..., description="Items per page")
    total_pages: int = Field(..., description="Total number of pages")

    model_config = ConfigDict(from_attributes=True)
