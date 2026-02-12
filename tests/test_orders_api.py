"""
Essential tests for GET /orders endpoint pagination and filtering.

Covers the most critical functionality:
- Default pagination
- Custom pagination
- Status filtering
- Date filtering
- Amount filtering
- Combined filters
- Edge cases
- Invalid inputs
"""
import pytest
from datetime import datetime


class TestOrdersAPI:
    """Essential tests for orders pagination and filtering."""

    def test_default_pagination(self, client, sample_orders):
        """Test 1: Default pagination returns first 10 items with metadata."""
        response = client.get("/api/v1/orders")
        assert response.status_code == 200

        data = response.json()
        assert data["page"] == 1
        assert data["limit"] == 10
        assert data["total"] == 12
        assert len(data["items"]) == 10
        assert data["total_pages"] == 2

        # Orders should be sorted newest first
        created_dates = [datetime.fromisoformat(item["created_at"]) for item in data["items"]]
        assert created_dates == sorted(created_dates, reverse=True)

    def test_custom_pagination(self, client, sample_orders):
        """Test 2: Custom page and limit parameters work correctly."""
        response = client.get("/api/v1/orders?page=2&limit=5")
        assert response.status_code == 200

        data = response.json()
        assert data["page"] == 2
        assert data["limit"] == 5
        assert len(data["items"]) == 5
        assert data["total"] == 12
        assert data["total_pages"] == 3

    def test_filter_by_status(self, client, sample_orders):
        """Test 3: Filter orders by status."""
        response = client.get("/api/v1/orders?status=paid")
        assert response.status_code == 200

        data = response.json()
        assert data["total"] == 4  # 4 paid orders
        assert all(item["status"] == "paid" for item in data["items"])

    def test_filter_by_amount_range(self, client, sample_orders):
        """Test 4: Filter orders by amount range."""
        response = client.get("/api/v1/orders?min_amount=100&max_amount=200")
        assert response.status_code == 200

        data = response.json()
        assert data["total"] == 5

        for item in data["items"]:
            amount = float(item["total_amount"])
            assert 100 <= amount <= 200

    def test_filter_by_date_range(self, client, sample_orders):
        """Test 5: Filter orders by date range."""
        response = client.get(
            "/api/v1/orders?created_after=2026-02-12T15:00:00&created_before=2026-02-12T19:00:00"
        )
        assert response.status_code == 200

        data = response.json()
        assert data["total"] == 4

        for item in data["items"]:
            created_at = datetime.fromisoformat(item["created_at"])
            assert datetime(2026, 2, 12, 15, 0) <= created_at <= datetime(2026, 2, 12, 19, 0)

    def test_combined_filters(self, client, sample_orders):
        """Test 6: Combine status, amount, and date filters with pagination."""
        response = client.get(
            "/api/v1/orders?status=paid&min_amount=150&page=1&limit=5"
        )
        assert response.status_code == 200

        data = response.json()
        assert data["total"] == 3

        for item in data["items"]:
            assert item["status"] == "paid"
            assert float(item["total_amount"]) >= 150

    def test_empty_results(self, client, sample_orders):
        """Test 7: Filter with no matching results returns empty list."""
        response = client.get("/api/v1/orders?status=paid&max_amount=10")
        assert response.status_code == 200

        data = response.json()
        assert data["items"] == []
        assert data["total"] == 0
        assert data["total_pages"] == 0

    def test_page_beyond_total(self, client, sample_orders):
        """Test 8: Requesting page beyond total returns empty items."""
        response = client.get("/api/v1/orders?page=100")
        assert response.status_code == 200

        data = response.json()
        assert data["items"] == []
        assert data["total"] == 12
        assert data["page"] == 100

    def test_invalid_page_parameter(self, client, sample_orders):
        """Test 9: Invalid page parameter returns validation error."""
        response = client.get("/api/v1/orders?page=0")
        assert response.status_code == 422

        response = client.get("/api/v1/orders?page=-1")
        assert response.status_code == 422

    def test_invalid_limit_parameter(self, client, sample_orders):
        """Test 10: Invalid limit parameter returns validation error."""
        response = client.get("/api/v1/orders?limit=0")
        assert response.status_code == 422

        response = client.get("/api/v1/orders?limit=101")
        assert response.status_code == 422

    def test_invalid_status(self, client, sample_orders):
        """Test 11: Invalid status value returns validation error."""
        response = client.get("/api/v1/orders?status=invalid_status")
        assert response.status_code == 422

    def test_pagination_consistency(self, client, sample_orders):
        """Test 12: Paginating through all results returns each order exactly once."""
        all_order_ids = []
        page = 1
        limit = 3

        while True:
            response = client.get(f"/api/v1/orders?page={page}&limit={limit}")
            assert response.status_code == 200

            data = response.json()
            if not data["items"]:
                break

            for item in data["items"]:
                all_order_ids.append(item["id"])

            page += 1

        # Should have all 12 orders, each appearing exactly once
        assert len(all_order_ids) == 12
        assert len(set(all_order_ids)) == 12  # No duplicates

    def test_invalid_datetime_format_returns_422(self, client, sample_orders):
        response = client.get("/api/v1/orders?created_after=not-a-date")
        assert response.status_code == 422

    def test_conflicting_filters_return_empty(self, client, sample_orders):
        """
        Edge: Conflicting filters should return 200 with empty items, not 400/500.
        Example: a narrow date window + min_amount that can't exist in that window.
        """
        response = client.get(
            "/api/v1/orders?"
            "created_after=2026-02-12T15:00:00&created_before=2026-02-12T15:01:00&"
            "min_amount=999999"
        )
        assert response.status_code == 200
        data = response.json()
        assert data["items"] == []
        assert data["total"] == 0
        assert data["total_pages"] == 0

    def test_filters_affect_total_and_total_pages(self, client, sample_orders):
        """
        Edge: total and total_pages must reflect filters (not the full table).
        This detects mismatched count-query logic.
        """
        response = client.get("/api/v1/orders?status=paid&limit=2")
        assert response.status_code == 200
        data = response.json()

        # You already expect 4 paid orders in another test
        assert data["total"] == 4
        assert data["limit"] == 2
        assert data["total_pages"] == 2  # ceil(4/2)

        # Items returned must match filter too
        assert all(item["status"] == "paid" for item in data["items"])

