"""Explicit, count-first retention operations for privacy-minimised records."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import delete, func, or_, select
from sqlalchemy.orm import Session

from backend.app.models.analysis import AnalysisRecord
from backend.app.models.audit import AuditEvent
from backend.app.models.feedback import FeedbackRecord


def _expired_feedback_filter(cutoff: datetime):
    expired_analysis_ids = select(AnalysisRecord.analysis_id).where(
        AnalysisRecord.created_at < cutoff
    )
    return or_(
        FeedbackRecord.created_at < cutoff,
        FeedbackRecord.analysis_id.in_(expired_analysis_ids),
    )


def cleanup_expired_records(
    session: Session, *, cutoff: datetime, apply: bool = False
) -> dict[str, int | bool]:
    feedback_filter = _expired_feedback_filter(cutoff)
    expired_feedback_ids = select(FeedbackRecord.feedback_id).where(
        feedback_filter
    )
    audit_filter = or_(
        AuditEvent.created_at < cutoff,
        (
            (AuditEvent.target_type == "feedback")
            & AuditEvent.target_identifier.in_(expired_feedback_ids)
        ),
    )
    counts: dict[str, int | bool] = {
        "analyses": session.scalar(
            select(func.count())
            .select_from(AnalysisRecord)
            .where(AnalysisRecord.created_at < cutoff)
        )
        or 0,
        "feedback": session.scalar(
            select(func.count())
            .select_from(FeedbackRecord)
            .where(feedback_filter)
        )
        or 0,
        "audit_events": session.scalar(
            select(func.count())
            .select_from(AuditEvent)
            .where(audit_filter)
        )
        or 0,
        "applied": apply,
    }
    if apply:
        session.execute(delete(AuditEvent).where(audit_filter))
        session.execute(delete(FeedbackRecord).where(feedback_filter))
        session.execute(
            delete(AnalysisRecord).where(AnalysisRecord.created_at < cutoff)
        )
    return counts
