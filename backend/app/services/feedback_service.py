"""Capability-checked feedback transaction; feedback is not ground truth."""

from __future__ import annotations

import hashlib
import hmac
from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy.orm import Session

from backend.app.core.exceptions import ApiError
from backend.app.models.analysis import AnalysisRecord
from backend.app.repositories.audit_repository import append_audit_event
from backend.app.repositories.feedback_repository import (
    create_feedback,
    get_feedback_for_analysis,
)


def submit_feedback(
    session: Session,
    *,
    analysis_id,
    capability_token: str,
    feedback_type: str,
    perceived_risk: str | None,
    consent_given: bool,
) -> tuple:
    if not consent_given:
        raise ApiError(422, "CONSENT_REQUIRED", "Feedback consent is required.")

    record = session.get(AnalysisRecord, analysis_id)
    if record is None:
        raise ApiError(404, "ANALYSIS_NOT_FOUND", "The analysis record was not found.")

    try:
        token_bytes = capability_token.encode("ascii")
    except UnicodeEncodeError as exc:
        raise ApiError(
            403,
            "INVALID_FEEDBACK_CAPABILITY",
            "Feedback capability is invalid.",
        ) from exc
    submitted_digest = hashlib.sha256(token_bytes).hexdigest()
    stored_digest = record.feedback_capability_digest
    if stored_digest is None or not hmac.compare_digest(submitted_digest, stored_digest):
        raise ApiError(403, "INVALID_FEEDBACK_CAPABILITY", "Feedback capability is invalid.")
    expires_at = record.feedback_capability_expires_at
    if expires_at is None:
        raise ApiError(403, "INVALID_FEEDBACK_CAPABILITY", "Feedback capability is invalid.")
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at <= datetime.now(timezone.utc):
        raise ApiError(403, "EXPIRED_FEEDBACK_CAPABILITY", "Feedback capability has expired.")

    if get_feedback_for_analysis(session, analysis_id) is not None:
        raise ApiError(409, "DUPLICATE_FEEDBACK", "Feedback was already submitted.")
    feedback = create_feedback(
        session,
        feedback_id=uuid4(),
        analysis_id=analysis_id,
        feedback_type=feedback_type,
        perceived_risk=perceived_risk,
        consent_given=consent_given,
    )
    append_audit_event(
        session,
        event_type="feedback_submitted",
        target_type="feedback",
        target_identifier=feedback.feedback_id,
        outcome="success",
        metadata={
            "feedback_type": feedback_type,
            "review_status": "pending",
        },
    )
    return feedback.feedback_id, feedback.review_status
