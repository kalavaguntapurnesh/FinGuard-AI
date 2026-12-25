"""Public feedback submission guarded by a short-lived analysis capability."""

from __future__ import annotations

import logging

from fastapi import APIRouter, Request
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from backend.app.core.exceptions import ApiError
from backend.app.schemas.errors import ErrorResponse
from backend.app.schemas.feedback import FeedbackRequest, FeedbackResponse
from backend.app.services.feedback_service import submit_feedback


router = APIRouter(tags=["feedback"])
LOGGER = logging.getLogger("finguard")


@router.post(
    "/feedback",
    response_model=FeedbackResponse,
    status_code=202,
    responses={
        400: {"model": ErrorResponse, "description": "Malformed feedback"},
        403: {"model": ErrorResponse, "description": "Invalid feedback capability"},
        404: {"model": ErrorResponse, "description": "Analysis not found"},
        409: {"model": ErrorResponse, "description": "Feedback already submitted"},
        422: {"model": ErrorResponse, "description": "Invalid feedback fields"},
        503: {"model": ErrorResponse, "description": "Persistence unavailable"},
    },
)
def create_feedback(
    payload: FeedbackRequest, request: Request
) -> FeedbackResponse:
    settings = request.app.state.settings
    runtime = getattr(request.app.state, "database_runtime", None)
    if not settings.database_enabled or runtime is None:
        raise ApiError(
            503,
            "FEEDBACK_UNAVAILABLE",
            "Feedback persistence is unavailable.",
        )
    try:
        with runtime.session_factory.begin() as session:
            feedback_id, _ = submit_feedback(
                session,
                analysis_id=payload.analysis_id,
                capability_token=payload.capability_token,
                feedback_type=payload.feedback_type,
                perceived_risk=payload.perceived_risk,
                consent_given=payload.consent,
            )
    except ApiError:
        raise
    except IntegrityError as exc:
        LOGGER.warning(
            "feedback_submission_conflict",
            extra={
                "event": "feedback_submission_conflict",
                "request_id": request.state.request_id,
                "category": type(exc).__name__,
            },
        )
        raise ApiError(409, "DUPLICATE_FEEDBACK", "Feedback was already submitted.") from exc
    except SQLAlchemyError as exc:
        LOGGER.error(
            "feedback_persistence_failed",
            extra={
                "event": "feedback_persistence_failed",
                "request_id": request.state.request_id,
                "category": type(exc).__name__,
            },
        )
        raise ApiError(
            503,
            "FEEDBACK_UNAVAILABLE",
            "Feedback persistence is unavailable.",
        ) from exc
    return FeedbackResponse(
        feedback_id=feedback_id,
        status="received_for_review",
    )
