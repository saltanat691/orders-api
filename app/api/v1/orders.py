"""
Orders router.
Endpoints:
- POST /orders: create order, return created order
Use SQLAlchemy session dependency get_db().
Return 201.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.models.order import OrderStatus
from app.schemas.order import OrderCreate, OrderRead
from app.core.db import get_db
from app.models import Order
from fastapi import Query
from sqlalchemy import select, func
from app.schemas.order import OrderListResponse

router = APIRouter(prefix="/orders", tags=["orders"])

@router.post("", response_model=OrderRead, status_code=status.HTTP_201_CREATED)
def create_order(order: OrderCreate, db: Session = Depends(get_db)):
    """
    Create a new order.
    - order: OrderCreate schema with customer_id, total_amount, status
    - db: SQLAlchemy session dependency
    Returns the created order as OrderRead schema.
    """
    db_order = Order(
        customer_id=order.customer_id,
        total_amount=order.total_amount,
        status=order.status
    )
    db.add(db_order)
    db.commit()
    db.refresh(db_order)  # Refresh to get the generated ID and created_at
    return db_order

# GET /orders?page=1&limit=10
# Pagination rules:
# - page is 1-based (page >= 1)
# - limit default 10, min 1, max 100
# - offset = (page - 1) * limit
# Behavior:
# - Query Orders ordered by created_at desc
# - total = total rows in orders table
# - pages = ceil(total / limit)
# - return OrdersPage(items, page, limit, total, pages)
# Use SQLAlchemy ORM Session and select() + func.count().
# Filtering for GET /orders
# Query params:
# - status: optional enum (pending|paid|shipped|canceled)
# - min_amount, max_amount: optional decimals, apply total_amount >= / <=
# - date_from, date_to: optional ISO dates (YYYY-MM-DD) or datetimes, apply created_at >= / <=
#
# Security + correctness requirements:
# - MUST use SQLAlchemy expressions (no string concatenation, no raw SQL)
# - Validate ranges: min_amount <= max_amount, date_from <= date_to
# - If invalid ranges -> return HTTP 422 (FastAPI validation) or 400 with clear message
# - Filters should be applied to BOTH:
#   1) items query
#   2) total count query (so total reflects filters)
# - Keep ordering: created_at desc

from datetime import datetime
from decimal import Decimal
from fastapi import HTTPException

@router.get("", response_model=OrderListResponse)
def list_orders(
    page: int = Query(1, ge=1, description="Page number (1-based)"),
    limit: int = Query(10, ge=1, le=100, description="Number of items per page"),
    status: str | None = Query(None, description="Filter by order status (pending|paid|shipped|canceled)"),
    min_amount: Decimal | None = Query(None, description="Filter by minimum total amount"),
    max_amount: Decimal | None = Query(None, description="Filter by maximum total amount"),
    date_from: datetime | None = Query(None, description="Filter by created_at from (inclusive)"),
    date_to: datetime | None = Query(None, description="Filter by created_at to (inclusive)"),
    db: Session = Depends(get_db)
):
    """
    List orders with pagination and optional filters.
    - page: 1-based page number
    - limit: items per page (default 10, max 100)
    - status: optional filter by order status
    - min_amount, max_amount: optional filters for total_amount range
    - date_from, date_to: optional filters for created_at range
    Returns paginated list of orders matching filters.
    """
    # Validate ranges
    if min_amount is not None and max_amount is not None and min_amount > max_amount:
        raise HTTPException(status_code=400, detail="min_amount cannot be greater than max_amount")
    if date_from is not None and date_to is not None and date_from > date_to:
        raise HTTPException(status_code=400, detail="date_from cannot be greater than date_to")

    filters = []
    if status is not None:
        try:
            status_enum = OrderStatus(status)  # Validate status value
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid status value")
        filters.append(Order.status == status_enum)
    if min_amount is not None:
        filters.append(Order.total_amount >= min_amount)
    if max_amount is not None:
        filters.append(Order.total_amount <= max_amount)
    if date_from is not None:
        filters.append(Order.created_at >= date_from)
    if date_to is not None:
        filters.append(Order.created_at <= date_to)

    # Query total count with filters
    total = db.execute(select(func.count()).select_from(Order).where(*filters)).scalar_one()
    pages = (total + limit - 1) // limit  # Calculate total pages

    # Query items with filters, ordering, and pagination
    offset = (page - 1) * limit
    items = db.execute(
        select(Order)
        .where(*filters)
        .order_by(Order.created_at.desc())
        .offset(offset)
        .limit(limit)
    ).scalars().all()

    return OrderListResponse(
        items=items,
        page=page,
        limit=limit,
        total=total,
        pages=pages
    )

