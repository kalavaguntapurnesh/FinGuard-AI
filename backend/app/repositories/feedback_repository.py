"""Feedback queries and insert-only submission operations."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.models.feedback import FeedbackRecord


def get_feedback_for_analysis(
    session: Session, analysis_id
) -> FeedbackRecord | None:
    return session.scalar(
        select(FeedbackRecord).where(FeedbackRecord.analysis_id == analysis_id)
    )


def create_feedback(
    session: Session,
    *,
    feedback_id,
    analysis_id,
    feedback_type: str,
    perceived_risk: str | None,
    consent_given: bool,
) -> FeedbackRecord:
    feedback = FeedbackRecord(
        feedback_id=feedback_id,
        analysis_id=analysis_id,
        feedback_type=feedback_type,
        perceived_risk=perceived_risk,
        consent_given=consent_given,
        review_status="pending",
    )
    session.add(feedback)
    session.flush()
    return feedback
