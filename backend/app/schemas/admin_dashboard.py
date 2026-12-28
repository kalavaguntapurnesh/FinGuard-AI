from __future__ import annotations

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict


TimeRange = Literal["24h", "7d", "30d", "all"]


class RiskDistribution(BaseModel):
    model_config = ConfigDict(extra="forbid")
    high: int
    medium: int
    low: int
    insufficient: int


class CategoryCount(BaseModel):
    model_config = ConfigDict(extra="forbid")
    category_id: str
    name: str
    count: int


class LatencyMetrics(BaseModel):
    model_config = ConfigDict(extra="forbid")
    sample_count: int
    average_ms: float | None
    median_ms: float | None
    p95_ms: float | None
    max_ms: float | None
    source: Literal["persisted_analysis_processing_duration"]


class HttpTelemetry(BaseModel):
    model_config = ConfigDict(extra="forbid")
    scope: Literal["process_local_memory"]
    sample_count: int
    success_count: int
    failed_count: int
    status_counts: dict[str, int]
    average_ms: float | None
    median_ms: float | None
    p95_ms: float | None
    max_ms: float | None
    error_rate: float | None
    resets_on_restart: Literal[True]


class AdminOverview(BaseModel):
    model_config = ConfigDict(extra="forbid")
    time_range: TimeRange
    window_start: datetime | None
    window_end: datetime
    persisted_analysis_count: int
    persisted_risk_distribution: RiskDistribution
    persisted_feedback_count: int
    pending_feedback_count: int
    analysis_latency: LatencyMetrics
    http_telemetry: HttpTelemetry
    system_status: Literal["healthy", "degraded", "unavailable", "unknown"]


class VolumePoint(BaseModel):
    model_config = ConfigDict(extra="forbid")
    timestamp: datetime
    all_analyses: int
    high_risk: int


class RiskAnalytics(BaseModel):
    model_config = ConfigDict(extra="forbid")
    time_range: TimeRange
    window_start: datetime | None
    window_end: datetime
    risk_distribution: RiskDistribution
    spam_distribution: dict[str, int]
    volume: list[VolumePoint]


class CategoryAnalytics(BaseModel):
    model_config = ConfigDict(extra="forbid")
    time_range: TimeRange
    window_start: datetime | None
    window_end: datetime
    category_counts: list[CategoryCount]
    no_observed_category_count: int
    category_data_available: bool
    multi_category_note: str


class ComponentHealth(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str
    status: Literal["healthy", "degraded", "unavailable", "unknown"]
    checked_at: datetime
    detail: str


class SystemHealth(BaseModel):
    model_config = ConfigDict(extra="forbid")
    checked_at: datetime
    overall_status: Literal["healthy", "degraded", "unavailable", "unknown"]
    components: list[ComponentHealth]


class MonitoringAlert(BaseModel):
    model_config = ConfigDict(extra="forbid")
    severity: Literal["critical", "warning", "info"]
    code: str
    message: str


class PerformanceMetrics(BaseModel):
    model_config = ConfigDict(extra="forbid")
    time_range: TimeRange
    window_start: datetime | None
    window_end: datetime
    analysis_latency: LatencyMetrics
    http_telemetry: HttpTelemetry
    alerts: list[MonitoringAlert]


class FeedbackItem(BaseModel):
    model_config = ConfigDict(extra="forbid")
    feedback_id: UUID
    analysis_id: UUID
    created_at: datetime
    feedback_type: str
    perceived_risk: str | None
    review_status: str
    reviewed_at: datetime | None
    reviewer_id: UUID | None
    review_outcome: str | None


class FeedbackList(BaseModel):
    model_config = ConfigDict(extra="forbid")
    items: list[FeedbackItem]
    next_cursor: str | None


class FeedbackReviewRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    review_status: Literal[
        "reviewed",
        "dismissed",
        "needs_investigation",
    ]
    review_outcome: Literal[
        "accepted",
        "rejected",
        "inconclusive",
        "dismissed",
        "needs_investigation",
    ]
