"""Protected administrator authentication and monitoring routes."""

from __future__ import annotations

import hashlib
import time
from datetime import datetime, timedelta, timezone
from typing import Literal
from uuid import UUID

import numpy as np
import yaml
from fastapi import APIRouter, Header, Request
from sqlalchemy import func, select

from backend.app.core.admin_auth import (
    create_session,
    get_admin_by_token,
    revoke_token,
    verify_password,
)
from backend.app.core.exceptions import ApiError
from backend.app.models.admin import AdminUser
from backend.app.models.analysis import AnalysisRecord
from backend.app.models.audit import AuditEvent
from backend.app.models.feedback import FeedbackRecord
from backend.app.schemas.admin import (
    AdminLoginRequest,
    AdminLoginResponse,
    AdminMeResponse,
    LogoutResponse,
)
from backend.app.schemas.admin_dashboard import (
    AdminOverview,
    CategoryAnalytics,
    CategoryCount,
    ComponentHealth,
    FeedbackItem,
    FeedbackList,
    FeedbackReviewRequest,
    HttpTelemetry,
    LatencyMetrics,
    MonitoringAlert,
    PerformanceMetrics,
    RiskAnalytics,
    RiskDistribution,
    SystemHealth,
    VolumePoint,
)


router = APIRouter(prefix="/admin", tags=["administrator"])
FAILED_LOGIN_LIMIT = 5
FAILED_LOGIN_WINDOW_SECONDS = 15 * 60


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _range_window(time_range: str) -> tuple[datetime | None, datetime]:
    now = _utc_now()
    return {
        "24h": (now - timedelta(hours=24), now),
        "7d": (now - timedelta(days=7), now),
        "30d": (now - timedelta(days=30), now),
        "all": (None, now),
    }[time_range]


def _runtime(request: Request):
    runtime = getattr(request.app.state, "database_runtime", None)
    if runtime is None:
        raise ApiError(503, "ADMIN_DATABASE_UNAVAILABLE", "Database is unavailable.")
    return runtime


def _bearer_token(authorization: str | None) -> str:
    if authorization is None:
        raise ApiError(401, "UNAUTHENTICATED", "Administrator authentication is required.")
    scheme, _, token = authorization.partition(" ")
    if scheme.casefold() != "bearer" or not token:
        raise ApiError(401, "UNAUTHENTICATED", "Administrator authentication is required.")
    return token


def _admin(request: Request, authorization: str | None) -> AdminUser:
    token = _bearer_token(authorization)
    runtime = _runtime(request)
    with runtime.session() as session:
        admin = get_admin_by_token(session, token)
        if admin is None:
            raise ApiError(401, "UNAUTHENTICATED", "Administrator session is invalid or expired.")
        session.expunge(admin)
        return admin


def _require_reviewer(request: Request, authorization: str | None) -> AdminUser:
    admin = _admin(request, authorization)
    if admin.role not in {"administrator", "reviewer"}:
        raise ApiError(403, "UNAUTHORISED", "Administrator access is required.")
    return admin


@router.post("/auth/login", response_model=AdminLoginResponse)
def login(payload: AdminLoginRequest, request: Request):
    runtime = _runtime(request)
    limiter = getattr(request.app.state, "failed_admin_logins", {})
    now = time.monotonic()
    key = payload.username.casefold()
    attempts = [
        timestamp
        for timestamp in limiter.get(key, [])
        if now - timestamp < FAILED_LOGIN_WINDOW_SECONDS
    ]
    if len(attempts) >= FAILED_LOGIN_LIMIT:
        raise ApiError(429, "LOGIN_RATE_LIMITED", "Too many login attempts.")

    with runtime.session_factory.begin() as session:
        admin = session.scalar(
            select(AdminUser).where(
                AdminUser.username == payload.username,
                AdminUser.is_active.is_(True),
            )
        )
        valid = admin is not None and verify_password(payload.password, admin.password_hash)
        if not valid:
            attempts.append(now)
            limiter[key] = attempts
            raise ApiError(401, "INVALID_CREDENTIALS", "Login credentials are invalid.")
        limiter.pop(key, None)
        ttl = request.app.state.settings.admin_session_ttl_minutes
        token = create_session(session, admin, ttl)

    return AdminLoginResponse(
        access_token=token,
        token_type="Bearer",
        expires_in_seconds=ttl * 60,
        username=admin.username,
        role=admin.role,
    )


@router.post("/auth/logout", response_model=LogoutResponse)
def logout(request: Request, authorization: str | None = Header(default=None)):
    token = _bearer_token(authorization)
    runtime = _runtime(request)
    with runtime.session_factory.begin() as session:
        if not revoke_token(session, token):
            raise ApiError(401, "UNAUTHENTICATED", "Administrator session is invalid or expired.")
    return LogoutResponse(logged_out=True)


@router.get("/auth/me", response_model=AdminMeResponse)
def me(request: Request, authorization: str | None = Header(default=None)):
    admin = _admin(request, authorization)
    return AdminMeResponse(
        admin_id=admin.admin_id,
        username=admin.username,
        role=admin.role,
    )


def _analysis_query(request: Request, time_range: str):
    runtime = _runtime(request)
    start, end = _range_window(time_range)
    with runtime.session() as session:
        statement = select(AnalysisRecord)
        if start is not None:
            statement = statement.where(
                AnalysisRecord.created_at >= start,
                AnalysisRecord.created_at <= end,
            )
        records = list(session.scalars(statement))
    return records, start, end


@router.get("/overview", response_model=AdminOverview)
def overview(
    request: Request,
    time_range: Literal["24h", "7d", "30d", "all"] = "24h",
    authorization: str | None = Header(default=None),
):
    _require_reviewer(request, authorization)
    records, start, end = _analysis_query(request, time_range)
    risk = {"high": 0, "medium": 0, "low": 0, "insufficient": 0}
    durations = []
    for record in records:
        durations.append(float(record.processing_duration_ms))
        risk.update({
            "high": risk["high"] + (record.risk_level == "HIGH_RISK"),
            "medium": risk["medium"] + (record.risk_level == "MEDIUM_RISK"),
            "low": risk["low"] + (record.risk_level == "LOW_OBSERVED_RISK"),
            "insufficient": risk["insufficient"] + (record.risk_level == "INSUFFICIENT_EVIDENCE"),
        })
    latency = _latency(durations)

    runtime = _runtime(request)
    with runtime.session() as session:
        feedback_statement = select(FeedbackRecord)
        if start is not None:
            feedback_statement = feedback_statement.where(
                FeedbackRecord.created_at >= start,
                FeedbackRecord.created_at <= end,
            )
        feedback = list(session.scalars(feedback_statement))
        pending = sum(item.review_status == "pending" for item in feedback)

    telemetry = _http_telemetry(request.app)
    db_available = runtime.check_connectivity()
    model_ready = bool(getattr(request.app.state, "model_ready", False))
    risk_ready = bool(getattr(request.app.state, "risk_engine_ready", False))
    status = "healthy" if db_available and model_ready and risk_ready else "degraded"
    if not db_available:
        status = "unavailable"

    return AdminOverview(
        time_range=time_range,
        window_start=start,
        window_end=end,
        persisted_analysis_count=len(records),
        persisted_risk_distribution=RiskDistribution(**risk),
        persisted_feedback_count=len(feedback),
        pending_feedback_count=pending,
        analysis_latency=latency,
        http_telemetry=telemetry,
        system_status=status,
    )


def _latency(durations: list[float]) -> LatencyMetrics:
    if not durations:
        return LatencyMetrics(
            sample_count=0,
            average_ms=None,
            median_ms=None,
            p95_ms=None,
            max_ms=None,
            source="persisted_analysis_processing_duration",
        )
    values = np.asarray(durations, dtype=float)
    return LatencyMetrics(
        sample_count=len(durations),
        average_ms=float(np.mean(values)),
        median_ms=float(np.median(values)),
        p95_ms=float(np.percentile(values, 95)),
        max_ms=float(np.max(values)),
        source="persisted_analysis_processing_duration",
    )


def _http_telemetry(app) -> HttpTelemetry:
    state = getattr(app.state, "http_telemetry", None)
    if not isinstance(state, dict):
        state = {"durations": [], "status_counts": {}, "success_count": 0, "failed_count": 0}
    durations = list(state["durations"])
    if durations:
        values = np.asarray(durations, dtype=float)
        average = float(np.mean(values))
        median = float(np.median(values))
        p95 = float(np.percentile(values, 95))
        maximum = float(np.max(values))
    else:
        average = median = p95 = maximum = None
    total = state["success_count"] + state["failed_count"]
    error_rate = (
        state["failed_count"] / total
        if total
        else None
    )
    return HttpTelemetry(
        scope="process_local_memory",
        sample_count=total,
        success_count=state["success_count"],
        failed_count=state["failed_count"],
        status_counts=dict(state["status_counts"]),
        average_ms=average,
        median_ms=median,
        p95_ms=p95,
        max_ms=maximum,
        error_rate=error_rate,
        resets_on_restart=True,
    )


@router.get("/risk-analytics", response_model=RiskAnalytics)
def risk_analytics(
    request: Request,
    time_range: Literal["24h", "7d", "30d", "all"] = "24h",
    authorization: str | None = Header(default=None),
):
    _require_reviewer(request, authorization)
    records, start, end = _analysis_query(request, time_range)
    risk = {"high": 0, "medium": 0, "low": 0, "insufficient": 0}
    spam = {"spam": 0, "ham": 0}
    buckets: dict[datetime, dict[str, int]] = {}
    bucket_minutes = 60
    for record in records:
        if record.risk_level == "HIGH_RISK":
            risk["high"] += 1
        elif record.risk_level == "MEDIUM_RISK":
            risk["medium"] += 1
        elif record.risk_level == "LOW_OBSERVED_RISK":
            risk["low"] += 1
        else:
            risk["insufficient"] += 1
        if record.spam_prediction in spam:
            spam[record.spam_prediction] += 1
        bucket = record.created_at.replace(minute=0, second=0, microsecond=0)
        buckets.setdefault(bucket, {"all": 0, "high": 0})
        buckets[bucket]["all"] += 1
        buckets[bucket]["high"] += record.risk_level == "HIGH_RISK"
    volume = [
        VolumePoint(
            timestamp=bucket,
            all_analyses=counts["all"],
            high_risk=counts["high"],
        )
        for bucket, counts in sorted(buckets.items())
    ]
    return RiskAnalytics(
        time_range=time_range,
        window_start=start,
        window_end=end,
        risk_distribution=RiskDistribution(**risk),
        spam_distribution=spam,
        volume=volume,
    )


@router.get("/categories", response_model=CategoryAnalytics)
def categories(
    request: Request,
    time_range: Literal["24h", "7d", "30d", "all"] = "24h",
    authorization: str | None = Header(default=None),
):
    _require_reviewer(request, authorization)
    records, start, end = _analysis_query(request, time_range)
    runtime = _runtime(request)
    category_counts: dict[str, int] = {}
    no_category = 0
    has_category_data = False
    for record in records:
        ids = getattr(record, "threat_category_ids", None)
        if ids is not None:
            has_category_data = True
            if len(ids) == 0:
                no_category += 1
        for category_id in ids or []:
            category_counts[str(category_id)] = category_counts.get(str(category_id), 0) + 1

    config_path = request.app.state.settings.resolve_project_path(
        "configs/financial_threat_categories.yaml"
    )
    mapping = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    names = {
        str(item["id"]): str(item["name"])
        for item in mapping["categories"]
    }
    counts = [
        CategoryCount(
            category_id=category_id,
            name=names.get(category_id, category_id),
            count=count,
        )
        for category_id, count in sorted(category_counts.items())
    ]
    return CategoryAnalytics(
        time_range=time_range,
        window_start=start,
        window_end=end,
        category_counts=counts,
        no_observed_category_count=no_category,
        category_data_available=has_category_data,
        multi_category_note="One analysis may contribute to multiple category counts.",
    )


@router.get("/performance", response_model=PerformanceMetrics)
def performance(
    request: Request,
    time_range: Literal["24h", "7d", "30d", "all"] = "24h",
    authorization: str | None = Header(default=None),
):
    _require_reviewer(request, authorization)
    records, start, end = _analysis_query(request, time_range)
    latency = _latency([float(record.processing_duration_ms) for record in records])
    telemetry = _http_telemetry(request.app)
    alerts: list[MonitoringAlert] = []
    if latency.sample_count >= 20 and latency.p95_ms is not None and latency.p95_ms > 1000:
        alerts.append(
            MonitoringAlert(
                severity="warning",
                code="ANALYSIS_P95_LATENCY",
                message="Persisted analysis P95 exceeded 1000 ms; investigate performance.",
            )
        )
    if telemetry.sample_count >= 20 and telemetry.error_rate is not None and telemetry.error_rate > 0.05:
        alerts.append(
            MonitoringAlert(
                severity="warning",
                code="HTTP_ERROR_RATE",
                message="Process-local HTTP error rate exceeded 5%; investigate failures.",
            )
        )
    if not request.app.state.model_ready:
        alerts.append(
            MonitoringAlert(
                severity="critical",
                code="MODEL_UNAVAILABLE",
                message="The historical SMS model is unavailable.",
            )
        )
    runtime = _runtime(request)
    if not runtime.check_connectivity():
        alerts.append(
            MonitoringAlert(
                severity="critical",
                code="DATABASE_UNAVAILABLE",
                message="The PostgreSQL database is unavailable.",
            )
        )
    if latency.sample_count < 20:
        alerts.append(
            MonitoringAlert(
                severity="info",
                code="INSUFFICIENT_ANALYSIS_SAMPLES",
                message="Fewer than 20 persisted analysis observations are available.",
            )
        )
    return PerformanceMetrics(
        time_range=time_range,
        window_start=start,
        window_end=end,
        analysis_latency=latency,
        http_telemetry=telemetry,
        alerts=alerts,
    )


@router.get("/system-health", response_model=SystemHealth)
def system_health(
    request: Request,
    authorization: str | None = Header(default=None),
):
    _require_reviewer(request, authorization)
    now = _utc_now()
    runtime = getattr(request.app.state, "database_runtime", None)
    db_status = "unavailable"
    db_detail = "Database connectivity was not available."
    if runtime is not None:
        db_status = "healthy" if runtime.check_connectivity() else "unavailable"
        db_detail = "PostgreSQL test or local database responded successfully." if db_status == "healthy" else "Database connectivity check failed."

    model_status = "healthy" if getattr(request.app.state, "model_ready", False) else "unavailable"
    risk_status = "healthy" if getattr(request.app.state, "risk_engine_ready", False) else "unavailable"
    category_status = "healthy"
    category_detail = "Financial threat category configuration loaded."
    try:
        category_path = request.app.state.settings.resolve_project_path(
            "configs/financial_threat_categories.yaml"
        )
        yaml.safe_load(category_path.read_text(encoding="utf-8"))
    except Exception:
        category_status = "unavailable"
        category_detail = "Financial threat category configuration could not be loaded."

    persistence_status = "healthy" if db_status == "healthy" and getattr(request.app.state, "database_schema_ready", False) else "degraded"
    persistence_detail = "Derived analysis persistence is available." if persistence_status == "healthy" else "Persistence is unavailable or degraded."

    components = [
        ComponentHealth(
            name="FastAPI backend",
            status="healthy",
            checked_at=now,
            detail="The authenticated API process responded.",
        ),
        ComponentHealth(
            name="PostgreSQL database",
            status=db_status,
            checked_at=now,
            detail=db_detail,
        ),
        ComponentHealth(
            name="Historical SMS model",
            status=model_status,
            checked_at=now,
            detail="Locked model loaded." if model_status == "healthy" else "Locked model unavailable.",
        ),
        ComponentHealth(
            name="Financial risk engine",
            status=risk_status,
            checked_at=now,
            detail="Frozen risk engine loaded." if risk_status == "healthy" else "Risk engine unavailable.",
        ),
        ComponentHealth(
            name="Financial threat categories",
            status=category_status,
            checked_at=now,
            detail=category_detail,
        ),
        ComponentHealth(
            name="Analysis persistence",
            status=persistence_status,
            checked_at=now,
            detail=persistence_detail,
        ),
    ]
    statuses = [item.status for item in components]
    overall = "healthy"
    if "unavailable" in statuses:
        overall = "unavailable"
    elif "degraded" in statuses:
        overall = "degraded"
    return SystemHealth(checked_at=now, overall_status=overall, components=components)


@router.get("/feedback", response_model=FeedbackList)
def list_feedback(
    request: Request,
    status: Literal["pending", "reviewed", "dismissed", "needs_investigation", "all"] = "pending",
    feedback_type: str | None = None,
    limit: int = 25,
    cursor: str | None = None,
    authorization: str | None = Header(default=None),
):
    admin = _require_reviewer(request, authorization)
    if limit < 1 or limit > 100:
        raise ApiError(422, "INVALID_REQUEST", "Limit must be from 1 to 100.")
    allowed_types = {
        "suspected_scam",
        "believed_legitimate",
        "unsure",
        "incorrect_risk_assessment",
        "explanation_unclear",
        "recommendation_not_helpful",
    }
    if feedback_type is not None and feedback_type not in allowed_types:
        raise ApiError(422, "INVALID_REQUEST", "Feedback type is not supported.")
    runtime = _runtime(request)
    with runtime.session() as session:
        statement = select(FeedbackRecord)
        if status != "all":
            statement = statement.where(FeedbackRecord.review_status == status)
        if feedback_type is not None:
            statement = statement.where(FeedbackRecord.feedback_type == feedback_type)
        statement = statement.order_by(FeedbackRecord.created_at.desc()).limit(limit + 1)
        rows = list(session.scalars(statement))
        items = [
            FeedbackItem(
                feedback_id=row.feedback_id,
                analysis_id=row.analysis_id,
                created_at=row.created_at,
                feedback_type=row.feedback_type,
                perceived_risk=row.perceived_risk,
                review_status=row.review_status,
                reviewed_at=row.reviewed_at,
                reviewer_id=row.reviewer_id,
                review_outcome=row.review_outcome,
            )
            for row in rows[:limit]
        ]
    return FeedbackList(items=items, next_cursor=None)


@router.patch("/feedback/{feedback_id}", response_model=FeedbackItem)
def review_feedback(
    feedback_id: UUID,
    payload: FeedbackReviewRequest,
    request: Request,
    authorization: str | None = Header(default=None),
):
    admin = _require_reviewer(request, authorization)
    runtime = _runtime(request)
    now = _utc_now()
    with runtime.session_factory.begin() as session:
        feedback = session.get(FeedbackRecord, feedback_id)
        if feedback is None:
            raise ApiError(404, "FEEDBACK_NOT_FOUND", "Feedback record was not found.")
        if feedback.review_status not in {"pending", "reviewed"}:
            raise ApiError(409, "INVALID_REVIEW_TRANSITION", "Feedback state cannot be changed.")
        allowed_status_outcomes = {
            "reviewed": {"accepted", "rejected", "inconclusive"},
            "dismissed": {"dismissed"},
            "needs_investigation": {"needs_investigation"},
        }
        if payload.review_outcome not in allowed_status_outcomes[payload.review_status]:
            raise ApiError(422, "INVALID_REVIEW_TRANSITION", "Review status and outcome do not match.")
        feedback.review_status = payload.review_status
        feedback.review_outcome = payload.review_outcome
        feedback.reviewed_at = now
        feedback.reviewer_id = admin.admin_id
        session.add(
            AuditEvent(
                event_id=__import__("uuid").uuid4(),
                event_type="feedback_review",
                actor_identifier=admin.admin_id,
                target_type="feedback",
                target_identifier=feedback.feedback_id,
                outcome="success",
                metadata_json={
                    "review_status": payload.review_status,
                    "review_outcome": payload.review_outcome,
                },
            )
        )
        session.flush()
        item = FeedbackItem(
            feedback_id=feedback.feedback_id,
            analysis_id=feedback.analysis_id,
            created_at=feedback.created_at,
            feedback_type=feedback.feedback_type,
            perceived_risk=feedback.perceived_risk,
            review_status=feedback.review_status,
            reviewed_at=feedback.reviewed_at,
            reviewer_id=feedback.reviewer_id,
            review_outcome=feedback.review_outcome,
        )
    return item
