"""API router aggregation."""

from fastapi import APIRouter

from app.api.analyze import router as analyze_router
from app.api.compare import router as compare_router
from app.api.health import router as health_router
from app.api.rewrite import router as rewrite_router

api_router = APIRouter(prefix="/api")
api_router.include_router(health_router, tags=["health"])
api_router.include_router(analyze_router, tags=["analysis"])
api_router.include_router(rewrite_router, tags=["rewrite"])
api_router.include_router(compare_router, tags=["compare"])
