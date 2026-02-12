from datetime import datetime
from decimal import Decimal
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.models.order import Order, OrderStatus
from app.schemas.order import (
    OrderCreate,
    OrderFilterParams,
    OrderRead,
    PaginatedOrderResponse,
)

router = APIRouter(tags=["orders"])


def apply_filters(query: select, filters: OrderFilterParams) -> select:
    """Apply filters to a query. Separated for reuse in count queries."""
    if filters.status is not None:
        query = query.where(Order.status == filters.status)

    if filters.created_after is not None:
        query = query.where(Order.created_at >= filters.created_after)

    if filters.created_before is not None:
        query = query.where(Order.created_at <= filters.created_before)

    if filters.min_amount is not None:
        query = query.where(Order.total_amount >= filters.min_amount)

    if filters.max_amount is not None:
        query = query.where(Order.total_amount <= filters.max_amount)

    return query


def build_orders_query(filters: OrderFilterParams) -> select:
    """Build SQLAlchemy query with filters and ordering applied."""
    query = select(Order)
    query = apply_filters(query, filters)
    # Always order by created_at descending (newest first)
    query = query.order_by(Order.created_at.desc())
    return query


@router.get("/orders", response_model=PaginatedOrderResponse)
def list_orders(
    page: int = Query(default=1, ge=1, description="Page number (starts at 1)"),
    limit: int = Query(
        default=10, ge=1, le=100, description="Items per page (max 100)"
    ),
    status: Optional[OrderStatus] = Query(None, description="Filter by order status"),
    created_after: Optional[datetime] = Query(
        None, description="Filter orders created after this date (inclusive)"
    ),
    created_before: Optional[datetime] = Query(
        None, description="Filter orders created before this date (inclusive)"
    ),
    min_amount: Optional[Decimal] = Query(
        None, ge=0, description="Minimum total amount (inclusive)"
    ),
    max_amount: Optional[Decimal] = Query(
        None, ge=0, description="Maximum total amount (inclusive)"
    ),
    db: Session = Depends(get_db),
) -> PaginatedOrderResponse:
    """
    Retrieve orders with pagination and optional filtering.

    - **page**: Page number starting at 1 (default: 1)
    - **limit**: Number of items per page, max 100 (default: 10)
    - **status**: Filter by order status (pending, paid, shipped, canceled)
    - **created_after**: Filter orders created after this date (inclusive)
    - **created_before**: Filter orders created before this date (inclusive)
    - **min_amount**: Minimum total amount (inclusive)
    - **max_amount**: Maximum total amount (inclusive)

    Returns paginated results with metadata including total count and total pages.

    **Security**: Uses parameterized queries via SQLAlchemy ORM (SQL injection safe).
    **Performance**: Optimized for 10K+ records with indexed columns and efficient count query.
    """
    try:
        # Create filter params and validate
        filters = OrderFilterParams(
            page=page,
            limit=limit,
            status=status,
            created_after=created_after,
            created_before=created_before,
            min_amount=min_amount,
            max_amount=max_amount,
        )
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e

    try:
        # Build filtered query
        base_query = build_orders_query(filters)

        # Get total count (optimized - count without unnecessary ORDER BY)
        count_query = select(func.count(Order.id))
        count_query = apply_filters(count_query, filters)
        total = db.execute(count_query).scalar_one()

        # Calculate offset for pagination
        offset = (filters.page - 1) * filters.limit

        # Execute paginated query
        paginated_query = base_query.offset(offset).limit(filters.limit)
        items = db.execute(paginated_query).scalars().all()

        # Calculate total pages (ceiling division)
        total_pages = (
            (total + filters.limit - 1) // filters.limit if total > 0 else 0
        )

        return PaginatedOrderResponse(
            items=items,
            total=total,
            page=filters.page,
            limit=filters.limit,
            total_pages=total_pages,
        )
    except SQLAlchemyError as e:
        raise HTTPException(
            status_code=500, detail="Database error occurred"
        ) from e


@router.post("/orders", response_model=OrderRead, status_code=status.HTTP_201_CREATED)
def create_order(payload: OrderCreate, db: Session = Depends(get_db)) -> OrderRead:
    """
    Create a new order.

    **Security**: Uses parameterized queries via SQLAlchemy ORM (SQL injection safe).
    **Error handling**: Rolls back transaction on database errors.
    """
    try:
        order = Order(
            customer_id=payload.customer_id,
            total_amount=payload.total_amount,
            status=OrderStatus(payload.status),
        )

        db.add(order)
        db.commit()
        db.refresh(order)

        return order
    except SQLAlchemyError as e:
        db.rollback()
        raise HTTPException(
            status_code=500, detail="Failed to create order"
        ) from e
