"""
FastAPI server entrypoint.
- loads settings from .env
- initializes DB dependency (SessionLocal)
- includes API router under /api/v1
- health endpoint
"""

from fastapi import FastAPI

from app.api.v1.orders import router as orders_router

app = FastAPI(title="Orders Management API", version="1.0.0")
# include router: /api/v1/orders

app.include_router(orders_router, prefix="/api/v1")


@app.get("/health", tags=["health"])
def health_check():
    """
    Health check endpoint.
    Returns 200 OK if the server is running.
    """
    return {"status": "ok"}
