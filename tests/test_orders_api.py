"""
Orders API tests (FastAPI + pytest).
Generate 12-15 tests covering:
- POST /api/v1/orders (happy path + validation errors)
- GET /api/v1/orders pagination (page/limit boundaries, empty result)
- GET /api/v1/orders filtering:
    - status
    - min_amount/max_amount
    - date_from/date_to (inclusive)
- Ensure filters affect BOTH items and total/pages
- Security: no SQL injection possible, but ensure invalid status/ranges return 400/422, not 500.

Use FastAPI TestClient.
Use an isolated test database (SQLite in-memory or temporary sqlite file).
Override get_db dependency to use test Session.
Create tables at start of test session and drop after.
Seed 50 orders via direct DB inserts or via POST endpoint.
"""
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.core.db import get_db, Base, engine
from sqlalchemy.orm import sessionmaker
from app.models import Order
from datetime import datetime, timedelta
from decimal import Decimal

# Create a new SessionLocal for testing
TestSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

@pytest.fixture(scope="session")
def db():
    # Create tables
    Base.metadata.create_all(bind=engine)
    # Provide a session to the tests
    db = TestSessionLocal()
    yield db
    db.close()
    # Drop tables after tests
    Base.metadata.drop_all(bind=engine)

@pytest.fixture(scope="session")
def client(db):
    # Override get_db dependency to use test session
    def override_get_db():
        try:
            yield db
        finally:
            pass  # Don't close the session here, it's managed by the fixture

    app.dependency_overrides[get_db] = override_get_db
    return TestClient(app)

@pytest.fixture(scope="session", autouse=True)
def seed_orders(db):
    # Seed 50 orders with varying data
    for i in range(50):
        order = Order(
            customer_id=f"customer_{i%5}",  # 5 unique customers
            total_amount=Decimal("10.00") + i,  # Varying amounts
            status=["pending", "paid", "shipped"][i % 3],  # Cycle through statuses
            created_at=datetime.utcnow() - timedelta(days=i)  # Varying dates
        )
        db.add(order)
    db.commit()

def test_create_order(client):
    response = client.post("/api/v1/orders", json={
        "customer_id": "test_customer",
        "total_amount": "99.99",
        "status": "pending"
    })
    assert response.status_code == 201
    data = response.json()
    assert data["customer_id"] == "test_customer"
    assert Decimal(data["total_amount"]) == Decimal("99.99")
    assert data["status"] == "pending"
    assert "id" in data
    assert "created_at" in data

def test_create_order_validation(client):
    # Missing customer_id
    response = client.post("/api/v1/orders", json={
        "total_amount": "50.00"
    })
    assert response.status_code == 422

    # Invalid total_amount
    response = client.post("/api/v1/orders", json={
        "customer_id": "test_customer",
        "total_amount": "invalid"
    })
    assert response.status_code == 422

    # Invalid status
    response = client.post("/api/v1/orders", json={
        "customer_id": "test_customer",
        "total_amount": "50.00",
        "status": "invalid_status"
    })
    assert response.status_code == 422

def test_get_orders_pagination(client):
    # Get first page with default limit
    response = client.get("/api/v1/orders")
    assert response.status_code == 200
    data = response.json()
    assert data["page"] == 1
    assert data["limit"] == 10
    assert data["total"] == 51  # 50 seeded + 1 created in previous test
    assert data["pages"] == 6
    assert len(data["items"]) == 10

    # Get second page
    response = client.get("/api/v1/orders?page=2")
    assert response.status_code == 200
    data = response.json()
    assert data["page"] == 2
    assert len(data["items"]) == 10

    # Get last page with remaining items
    response = client.get("/api/v1/orders?page=6")
    assert response.status_code == 200
    data = response.json()
    assert data["page"] == 6
    assert len(data["items"]) == 1

def test_get_orders_filtering(client):
    # Filter by status
    response = client.get("/api/v1/orders?status=paid")
    assert response.status_code == 200
    data = response.json()
    assert all(item["status"] == "paid" for item in data["items"])

    # Filter by amount range
    response = client.get("/api/v1/orders?min_amount=20&max_amount=30")
    assert response.status_code == 200
    data = response.json()
    for item in data["items"]:
        amt = Decimal(item["total_amount"])
        assert Decimal("20") <= amt <= Decimal("30")

    # Filter by date range (inclusive)
    now = datetime.utcnow()
    date_from = (now - timedelta(days=10)).isoformat()
    date_to = now.isoformat()
    response = client.get(f"/api/v1/orders?date_from={date_from}&date_to={date_to}")
    assert response.status_code == 200
    data = response.json()
    assert all(date_from <= item["created_at"] <= date_to for item in data["items"])

def test_get_orders_invalid_filters(client):
    # Invalid status
    response = client.get("/api/v1/orders?status=invalid_status")
    assert response.status_code == 400

    # Invalid amount range
    response = client.get("/api/v1/orders?min_amount=30&max_amount=20")
    assert response.status_code == 400

    # Invalid date range
    now = datetime.utcnow()
    date_from = (now - timedelta(days=10)).isoformat()
    date_to = (now - timedelta(days=20)).isoformat()
    response = client.get(f"/api/v1/orders?date_from={date_from}&date_to={date_to}")
    assert response.status_code == 400

def test_filter_returns_empty_result_set(client):
    # Filter that matches nothing
    r = client.get("/api/v1/orders?status=canceled&limit=10")
    assert r.status_code == 200

    data = r.json()
    assert data["items"] == []
    assert data["total"] == 0
    assert data["pages"] == 0
    assert data["page"] == 1
    assert data["limit"] == 10

def test_pagination_page_out_of_range_after_filtering(client):
    # Page way beyond available pages
    r = client.get("/api/v1/orders?page=10&limit=10")
    assert r.status_code == 200

    data = r.json()
    assert data["items"] == []
    assert data["total"] == 51
    assert data["pages"] == 6
    assert data["page"] == 10

from datetime import datetime, timezone

def test_date_filter_is_inclusive(client):
    now = datetime.utcnow()
    # --- Pick two boundary dates that SHOULD be included
    # We expect orders created at day 10 and day 20 to be included
    date_from = (now - timedelta(days=20)).isoformat()
    date_to = (now - timedelta(days=10)).isoformat()

    r = client.get(
        f"/api/v1/orders?date_from={date_from}&date_to={date_to}&limit=100"
    )
    assert r.status_code == 200

    data = r.json()

    # Expected orders: days 10..20 inclusive → 10 orders
    assert data["total"] == 10
    assert len(data["items"]) == 10

    # Extra safety: ensure every returned item is within bounds (inclusive)
    for item in data["items"]:
        created_at = datetime.fromisoformat(item["created_at"])
        assert (now - timedelta(days=20)) <= created_at <= (now - timedelta(days=10))

