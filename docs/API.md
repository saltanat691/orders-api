# Orders Management API Documentation

## Table of Contents
- [Overview](#overview)
- [Authentication](#authentication)
- [Endpoints](#endpoints)
- [Error Handling](#error-handling)
- [Performance & Security](#performance--security)

## Overview

Base URL: `http://localhost:8000/api/v1`

The Orders Management API provides endpoints for creating and retrieving orders with advanced pagination and filtering capabilities.

### Response Format
All responses are in JSON format with appropriate HTTP status codes.

### Date/Time Format
All timestamps use ISO 8601 format: `YYYY-MM-DDTHH:MM:SS`

Example: `2026-02-12T15:30:00`

---

## Authentication

Currently, no authentication is required. (To be implemented in future versions)

---

## Endpoints

### GET /orders

Retrieve a paginated list of orders with optional filtering.

#### Request

**URL**: `/api/v1/orders`

**Method**: `GET`

**Query Parameters**:

| Parameter | Type | Required | Default | Validation | Description |
|-----------|------|----------|---------|------------|-------------|
| `page` | integer | No | 1 | ≥ 1 | Page number (starts at 1) |
| `limit` | integer | No | 10 | 1-100 | Number of items per page |
| `status` | string | No | - | enum: `pending`, `paid`, `shipped`, `canceled` | Filter by order status |
| `created_after` | datetime | No | - | ISO 8601 format | Filter orders created after this date (inclusive) |
| `created_before` | datetime | No | - | ISO 8601 format | Filter orders created before this date (inclusive) |
| `min_amount` | decimal | No | - | ≥ 0 | Minimum order amount (inclusive) |
| `max_amount` | decimal | No | - | ≥ 0 | Maximum order amount (inclusive) |

#### Response

**Status Code**: `200 OK`

**Response Schema**:
```json
{
  "items": [
    {
      "id": 1,
      "customer_id": "string",
      "total_amount": "decimal",
      "status": "string",
      "created_at": "datetime"
    }
  ],
  "total": "integer",
  "page": "integer",
  "limit": "integer",
  "total_pages": "integer"
}
```

**Field Descriptions**:
- `items`: Array of order objects for the current page
- `total`: Total number of orders matching the filters
- `page`: Current page number
- `limit`: Number of items per page
- `total_pages`: Total number of pages available

#### Examples

**Example 1: Default pagination (first 10 orders)**

Request:
```bash
GET /api/v1/orders
```

Response (200 OK):
```json
{
  "items": [
    {
      "id": 12,
      "customer_id": "cust002",
      "total_amount": "250.00",
      "status": "paid",
      "created_at": "2026-02-12T19:15:00"
    },
    {
      "id": 11,
      "customer_id": "cust004",
      "total_amount": "125.25",
      "status": "pending",
      "created_at": "2026-02-12T18:45:00"
    }
  ],
  "total": 12,
  "page": 1,
  "limit": 10,
  "total_pages": 2
}
```

**Example 2: Custom pagination (page 2, 5 items per page)**

Request:
```bash
GET /api/v1/orders?page=2&limit=5
```

Response (200 OK):
```json
{
  "items": [
    {
      "id": 7,
      "customer_id": "cust005",
      "total_amount": "300.00",
      "status": "canceled",
      "created_at": "2026-02-12T13:45:00"
    }
  ],
  "total": 12,
  "page": 2,
  "limit": 5,
  "total_pages": 3
}
```

**Example 3: Filter by status**

Request:
```bash
GET /api/v1/orders?status=paid
```

Response (200 OK):
```json
{
  "items": [
    {
      "id": 12,
      "customer_id": "cust002",
      "total_amount": "250.00",
      "status": "paid",
      "created_at": "2026-02-12T19:15:00"
    },
    {
      "id": 9,
      "customer_id": "cust001",
      "total_amount": "175.50",
      "status": "paid",
      "created_at": "2026-02-12T16:00:00"
    }
  ],
  "total": 4,
  "page": 1,
  "limit": 10,
  "total_pages": 1
}
```

**Example 4: Filter by date range**

Request:
```bash
GET /api/v1/orders?created_after=2026-02-12T15:00:00&created_before=2026-02-12T19:00:00
```

Response (200 OK):
```json
{
  "items": [
    {
      "id": 11,
      "customer_id": "cust004",
      "total_amount": "125.25",
      "status": "pending",
      "created_at": "2026-02-12T18:45:00"
    },
    {
      "id": 10,
      "customer_id": "cust006",
      "total_amount": "89.99",
      "status": "shipped",
      "created_at": "2026-02-12T17:30:00"
    }
  ],
  "total": 4,
  "page": 1,
  "limit": 10,
  "total_pages": 1
}
```

**Example 5: Filter by amount range**

Request:
```bash
GET /api/v1/orders?min_amount=100&max_amount=200
```

Response (200 OK):
```json
{
  "items": [
    {
      "id": 11,
      "customer_id": "cust004",
      "total_amount": "125.25",
      "status": "pending",
      "created_at": "2026-02-12T18:45:00"
    },
    {
      "id": 9,
      "customer_id": "cust001",
      "total_amount": "175.50",
      "status": "paid",
      "created_at": "2026-02-12T16:00:00"
    }
  ],
  "total": 5,
  "page": 1,
  "limit": 10,
  "total_pages": 1
}
```

**Example 6: Combined filters**

Request:
```bash
GET /api/v1/orders?status=paid&min_amount=150&page=1&limit=5
```

Response (200 OK):
```json
{
  "items": [
    {
      "id": 12,
      "customer_id": "cust002",
      "total_amount": "250.00",
      "status": "paid",
      "created_at": "2026-02-12T19:15:00"
    },
    {
      "id": 9,
      "customer_id": "cust001",
      "total_amount": "175.50",
      "status": "paid",
      "created_at": "2026-02-12T16:00:00"
    }
  ],
  "total": 3,
  "page": 1,
  "limit": 5,
  "total_pages": 1
}
```

**Example 7: Empty results**

Request:
```bash
GET /api/v1/orders?status=paid&max_amount=10
```

Response (200 OK):
```json
{
  "items": [],
  "total": 0,
  "page": 1,
  "limit": 10,
  "total_pages": 0
}
```

#### Error Responses

**Invalid page parameter (422 Unprocessable Entity)**

Request:
```bash
GET /api/v1/orders?page=0
```

Response (422):
```json
{
  "detail": [
    {
      "type": "greater_than_equal",
      "loc": ["query", "page"],
      "msg": "Input should be greater than or equal to 1",
      "input": "0"
    }
  ]
}
```

**Invalid limit (422 Unprocessable Entity)**

Request:
```bash
GET /api/v1/orders?limit=101
```

Response (422):
```json
{
  "detail": [
    {
      "type": "less_than_equal",
      "loc": ["query", "limit"],
      "msg": "Input should be less than or equal to 100",
      "input": "101"
    }
  ]
}
```

**Invalid status (422 Unprocessable Entity)**

Request:
```bash
GET /api/v1/orders?status=invalid_status
```

Response (422):
```json
{
  "detail": [
    {
      "type": "enum",
      "loc": ["query", "status"],
      "msg": "Input should be 'pending', 'paid', 'shipped' or 'canceled'"
    }
  ]
}
```

**Invalid date range (422 Unprocessable Entity)**

Request:
```bash
GET /api/v1/orders?created_after=2026-02-13&created_before=2026-02-12
```

Response (422):
```json
{
  "detail": "created_after must be before created_before"
}
```

---

### POST /orders

Create a new order.

#### Request

**URL**: `/api/v1/orders`

**Method**: `POST`

**Content-Type**: `application/json`

**Request Body**:
```json
{
  "customer_id": "string",
  "total_amount": "decimal",
  "status": "string (optional, default: pending)"
}
```

**Field Validations**:
- `customer_id`: Required, non-empty string
- `total_amount`: Required, decimal number ≥ 0
- `status`: Optional, one of: `pending`, `paid`, `shipped`, `canceled` (default: `pending`)

#### Response

**Status Code**: `201 Created`

**Response Schema**:
```json
{
  "id": "integer",
  "customer_id": "string",
  "total_amount": "decimal",
  "status": "string",
  "created_at": "datetime"
}
```

#### Examples

**Example: Create a new order**

Request:
```bash
POST /api/v1/orders
Content-Type: application/json

{
  "customer_id": "cust007",
  "total_amount": 149.99,
  "status": "pending"
}
```

Response (201 Created):
```json
{
  "id": 13,
  "customer_id": "cust007",
  "total_amount": "149.99",
  "status": "pending",
  "created_at": "2026-02-12T20:00:00"
}
```

**Example: Create order with default status**

Request:
```bash
POST /api/v1/orders
Content-Type: application/json

{
  "customer_id": "cust008",
  "total_amount": 99.50
}
```

Response (201 Created):
```json
{
  "id": 14,
  "customer_id": "cust008",
  "total_amount": "99.50",
  "status": "pending",
  "created_at": "2026-02-12T20:05:00"
}
```

#### Error Responses

**Missing required field (422 Unprocessable Entity)**

Request:
```bash
POST /api/v1/orders
Content-Type: application/json

{
  "customer_id": "cust009"
}
```

Response (422):
```json
{
  "detail": [
    {
      "type": "missing",
      "loc": ["body", "total_amount"],
      "msg": "Field required"
    }
  ]
}
```

**Invalid amount (422 Unprocessable Entity)**

Request:
```bash
POST /api/v1/orders
Content-Type: application/json

{
  "customer_id": "cust009",
  "total_amount": -10
}
```

Response (422):
```json
{
  "detail": [
    {
      "type": "greater_than_equal",
      "loc": ["body", "total_amount"],
      "msg": "Input should be greater than or equal to 0"
    }
  ]
}
```

---

### GET /health

Health check endpoint to verify API is running.

#### Request

**URL**: `/health`

**Method**: `GET`

#### Response

**Status Code**: `200 OK`

**Response Body**:
```json
{
  "status": "ok"
}
```

---

## Error Handling

### HTTP Status Codes

| Status Code | Description |
|-------------|-------------|
| 200 | Success - Request completed successfully |
| 201 | Created - Resource created successfully |
| 422 | Unprocessable Entity - Validation error (invalid parameters) |
| 500 | Internal Server Error - Database or server error |

### Error Response Format

All error responses follow this structure:

```json
{
  "detail": "Error message" or [{"type": "error_type", "loc": ["location"], "msg": "message"}]
}
```

---

## Performance & Security

### Security

**SQL Injection Protection**: ✅
- All queries use SQLAlchemy ORM with parameterized queries
- User inputs are validated through Pydantic schemas
- No raw SQL queries are executed

**Input Validation**: ✅
- All parameters validated by Pydantic v2
- Type checking and range validation enforced
- Enum validation for status fields

### Performance

**Optimized for 10K+ Records**: ✅

1. **Indexed Columns**:
   - `id` (primary key)
   - `customer_id`
   - `status`
   - `created_at`

2. **Query Optimization**:
   - Efficient count queries without unnecessary ORDER BY
   - Filters applied at database level
   - Maximum limit of 100 items per page prevents memory issues

3. **Expected Performance** (with 10K+ records):
   - Filter by status: ~10-50ms
   - Filter by date range: ~10-50ms
   - Combined filters: ~20-100ms
   - Pagination overhead: ~5-10ms per page

### Best Practices

1. **Pagination**:
   - Always use pagination for large result sets
   - Keep `limit` ≤ 100 for optimal performance
   - Use filters to reduce result set size

2. **Filtering**:
   - Combine filters to narrow results
   - Use indexed columns (`status`, `created_at`) for best performance
   - Date filters use indexed `created_at` column (very efficient)

3. **Date Ranges**:
   - Always provide both `created_after` and `created_before` for bounded queries
   - Use specific time ranges to improve query performance

---

## Interactive API Documentation

FastAPI provides interactive API documentation at:

- **Swagger UI**: `http://localhost:8000/docs`
- **ReDoc**: `http://localhost:8000/redoc`
- **OpenAPI Schema**: `http://localhost:8000/openapi.json`

Use these tools to:
- Explore all endpoints
- Try out API requests directly in the browser
- View request/response schemas
- Test different parameter combinations