"""Versioned public API and health routes."""

from fastapi import APIRouter

from backend.app.api.routes.analysis import router as analysis_router
from backend.app.api.routes.feedback import router as feedback_router
from backend.app.api.routes.health import router as health_router
from backend.app.api.routes.admin import router as admin_router


def build_router(api_prefix: str) -> APIRouter:
    router = APIRouter()
    router.include_router(health_router)
    router.include_router(analysis_router, prefix=api_prefix)
    router.include_router(feedback_router, prefix=api_prefix)
    router.include_router(admin_router, prefix=api_prefix)
    return router
