"""Liveness and readiness schemas."""

from typing import Literal

from pydantic import BaseModel, ConfigDict


class HealthResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: Literal["alive"]


class ReadinessComponents(BaseModel):
    model_config = ConfigDict(extra="forbid")
    model: Literal["available", "unavailable"]
    risk_engine: Literal["available", "unavailable"]
    database: Literal["available", "unavailable", "disabled"]
    persistence: Literal["available", "unavailable", "disabled"]


class ReadinessResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: Literal["ready", "degraded", "not_ready"]
    components: ReadinessComponents
