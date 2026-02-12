"""Pytest configuration and fixtures for testing."""
import pytest
from datetime import datetime
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.core.db import Base, get_db
from app.models.order import Order, OrderStatus


# Create in-memory SQLite database for testing
SQLALCHEMY_TEST_DATABASE_URL = "sqlite:///:memory:"

engine = create_engine(
    SQLALCHEMY_TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture
def db_session():
    """Create a fresh database session for each test."""
    Base.metadata.create_all(bind=engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture
def client(db_session):
    """Create a test client with overridden database dependency."""
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def sample_orders(db_session):
    """Create sample orders for testing."""
    orders = [
        Order(
            customer_id="cust001",
            status=OrderStatus.pending,
            total_amount=99.99,
            created_at=datetime(2026, 2, 10, 10, 0, 0),
            updated_at=datetime(2026, 2, 10, 10, 0, 0),
        ),
        Order(
            customer_id="cust002",
            status=OrderStatus.paid,
            total_amount=150.50,
            created_at=datetime(2026, 2, 11, 11, 30, 0),
            updated_at=datetime(2026, 2, 11, 11, 30, 0),
        ),
        Order(
            customer_id="cust003",
            status=OrderStatus.shipped,
            total_amount=75.25,
            created_at=datetime(2026, 2, 11, 14, 15, 0),
            updated_at=datetime(2026, 2, 11, 14, 15, 0),
        ),
        Order(
            customer_id="cust001",
            status=OrderStatus.pending,
            total_amount=200.00,
            created_at=datetime(2026, 2, 12, 9, 0, 0),
            updated_at=datetime(2026, 2, 12, 9, 0, 0),
        ),
        Order(
            customer_id="cust004",
            status=OrderStatus.paid,
            total_amount=45.99,
            created_at=datetime(2026, 2, 12, 10, 30, 0),
            updated_at=datetime(2026, 2, 12, 10, 30, 0),
        ),
        Order(
            customer_id="cust002",
            status=OrderStatus.shipped,
            total_amount=120.75,
            created_at=datetime(2026, 2, 12, 12, 0, 0),
            updated_at=datetime(2026, 2, 12, 12, 0, 0),
        ),
        Order(
            customer_id="cust005",
            status=OrderStatus.canceled,
            total_amount=300.00,
            created_at=datetime(2026, 2, 12, 13, 45, 0),
            updated_at=datetime(2026, 2, 12, 13, 45, 0),
        ),
        Order(
            customer_id="cust003",
            status=OrderStatus.pending,
            total_amount=55.00,
            created_at=datetime(2026, 2, 12, 15, 20, 0),
            updated_at=datetime(2026, 2, 12, 15, 20, 0),
        ),
        Order(
            customer_id="cust001",
            status=OrderStatus.paid,
            total_amount=175.50,
            created_at=datetime(2026, 2, 12, 16, 0, 0),
            updated_at=datetime(2026, 2, 12, 16, 0, 0),
        ),
        Order(
            customer_id="cust006",
            status=OrderStatus.shipped,
            total_amount=89.99,
            created_at=datetime(2026, 2, 12, 17, 30, 0),
            updated_at=datetime(2026, 2, 12, 17, 30, 0),
        ),
        Order(
            customer_id="cust004",
            status=OrderStatus.pending,
            total_amount=125.25,
            created_at=datetime(2026, 2, 12, 18, 45, 0),
            updated_at=datetime(2026, 2, 12, 18, 45, 0),
        ),
        Order(
            customer_id="cust002",
            status=OrderStatus.paid,
            total_amount=250.00,
            created_at=datetime(2026, 2, 12, 19, 15, 0),
            updated_at=datetime(2026, 2, 12, 19, 15, 0),
        ),
    ]

    for order in orders:
        db_session.add(order)
    db_session.commit()

    return orders