"""FastAPI application factory for FinGuard AI."""

from __future__ import annotations

import logging
import threading
from contextlib import asynccontextmanager
from typing import Callable

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from backend.app.api.router import build_router
from backend.app.core.config import Settings, get_settings
from backend.app.core.exceptions import ApiError
from backend.app.core.lifespan import create_lifespan
from backend.app.core.logging import configure_logging
from backend.app.middleware.request_context import RequestContextMiddleware
from backend.app.schemas.errors import ErrorResponse


def create_app(
    settings: Settings | None = None,
    runtime_loader: Callable | None = None,
) -> FastAPI:
    app_settings = settings or get_settings()
    logger = configure_logging(app_settings.log_level)
    lifespan = (
        create_lifespan(app_settings, logger)
        if runtime_loader is None
        else create_lifespan(app_settings, logger, runtime_loader)
    )
    app = FastAPI(
        title=app_settings.app_name,
        version=app_settings.app_version,
        description=(
            "Defensive SMS spam and financial-risk decision support. "
            "This prototype does not verify fraud or sender identity."
        ),
        docs_url="/docs" if not app_settings.api_env_is_production else None,
        redoc_url="/redoc" if not app_settings.api_env_is_production else None,
        openapi_url="/openapi.json" if not app_settings.api_env_is_production else None,
        lifespan=lifespan,
    )
    app.state.settings = app_settings
    app.state.logger = logger
    app.state.analysis_semaphore = threading.BoundedSemaphore(
        app_settings.max_concurrent_analyses
    )
    app.state.http_telemetry = {
        "durations": [],
        "status_counts": {},
        "success_count": 0,
        "failed_count": 0,
    }
    app.state.failed_admin_logins = {}
    app.include_router(build_router(app_settings.api_prefix))

    @app.get("/", tags=["service"])
    def root() -> dict[str, str]:
        return {
            "name": app_settings.app_name,
            "version": app_settings.app_version,
            "purpose": "Defensive SMS analysis and financial-risk decision support.",
            "api_documentation": (
                "/docs"
                if not app_settings.api_env_is_production
                else "Unavailable outside local development."
            ),
        }

    @app.exception_handler(ApiError)
    async def api_error_handler(request: Request, exc: ApiError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content=ErrorResponse(
                error={
                    "code": exc.code,
                    "message": exc.public_message,
                    "request_id": request.state.request_id,
                }
            ).model_dump(),
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        error_types = {str(error.get("type", "")) for error in exc.errors()}
        code = "MALFORMED_JSON" if "json_invalid" in error_types else "INVALID_REQUEST"
        message = (
            "Request body contains invalid JSON."
            if code == "MALFORMED_JSON"
            else "Request validation failed."
        )
        return JSONResponse(
            status_code=400 if code == "MALFORMED_JSON" else 422,
            content=ErrorResponse(
                error={
                    "code": code,
                    "message": message,
                    "request_id": request.state.request_id,
                }
            ).model_dump(),
        )

    @app.exception_handler(StarletteHTTPException)
    async def http_error_handler(
        request: Request, exc: StarletteHTTPException
    ) -> JSONResponse:
        known = {
            404: ("NOT_FOUND", "The requested resource was not found."),
            405: ("METHOD_NOT_ALLOWED", "The HTTP method is not allowed."),
            503: ("SERVICE_UNAVAILABLE", "Required service components are unavailable."),
        }
        code, message = known.get(
            exc.status_code, ("HTTP_ERROR", "The request could not be completed.")
        )
        return JSONResponse(
            status_code=exc.status_code,
            content=ErrorResponse(
                error={
                    "code": code,
                    "message": message,
                    "request_id": request.state.request_id,
                }
            ).model_dump(),
        )

    @app.exception_handler(Exception)
    async def unexpected_error_handler(
        request: Request, exc: Exception
    ) -> JSONResponse:
        logger.error(
            "unexpected_error",
            extra={
                "event": "unexpected_error",
                "request_id": request.state.request_id,
                "category": type(exc).__name__,
            },
        )
        return JSONResponse(
            status_code=500,
            content=ErrorResponse(
                error={
                    "code": "INTERNAL_ERROR",
                    "message": "The request could not be completed.",
                    "request_id": request.state.request_id,
                }
            ).model_dump(),
        )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=app_settings.allowed_cors_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PATCH", "OPTIONS"],
        allow_headers=["Content-Type", "Authorization"],
        expose_headers=["X-Request-ID"],
    )
    app.add_middleware(
        RequestContextMiddleware,
        max_body_bytes=app_settings.max_request_body_bytes,
        api_prefix=app_settings.api_prefix,
        logger=logger,
    )
    return app


app = create_app()
