"""Service liveness and readiness endpoints."""

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from backend.app.schemas.health import (
    HealthResponse,
    ReadinessComponents,
    ReadinessResponse,
)

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(status="alive")


@router.get(
    "/ready",
    response_model=ReadinessResponse,
    responses={
        503: {
            "model": ReadinessResponse,
            "description": "Not ready; required components are unavailable",
        }
    },
)
def ready(request: Request) -> ReadinessResponse | JSONResponse:
    model_ready = bool(getattr(request.app.state, "model_ready", False))
    risk_ready = bool(getattr(request.app.state, "risk_engine_ready", False))
    settings = request.app.state.settings
    runtime = getattr(request.app.state, "database_runtime", None)
    if not settings.database_enabled:
        database_state = "disabled"
        persistence_state = "disabled"
    else:
        database_available = runtime is not None and runtime.check_connectivity()
        if (
            database_available
            and not getattr(request.app.state, "database_schema_ready", False)
            and request.app.state.analysis_service is not None
        ):
            request.app.state.database_schema_ready = (
                runtime.ensure_model_version_registered(
                    request.app.state.analysis_service
                )
            )
        database_state = "available" if database_available else "unavailable"
        persistence_ready = database_available and bool(
            getattr(request.app.state, "database_schema_ready", False)
        )
        persistence_state = "available" if persistence_ready else "unavailable"

    essential_ready = model_ready and risk_ready
    persistence_required = settings.analysis_persistence_policy == "required"
    if not essential_ready or (persistence_required and persistence_state != "available"):
        status = "not_ready"
    elif settings.database_enabled and persistence_state != "available":
        status = "degraded"
    else:
        status = "ready"
    response = ReadinessResponse(
        status=status,
        components=ReadinessComponents(
            model="available" if model_ready else "unavailable",
            risk_engine="available" if risk_ready else "unavailable",
            database=database_state,
            persistence=persistence_state,
        ),
    )
    if response.status == "not_ready":
        return JSONResponse(
            status_code=503,
            content=response.model_dump(),
        )
    return response
