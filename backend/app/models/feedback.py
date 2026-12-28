"""Structured, capability-authorised user feedback."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    UniqueConstraint,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from backend.app.models.base import Base


class FeedbackRecord(Base):
    __tablename__ = "feedback_records"
    __table_args__ = (
        UniqueConstraint("analysis_id", name="uq_feedback_records_analysis"),
        CheckConstraint(
            "feedback_type IN ('suspected_scam', 'believed_legitimate', 'unsure', "
            "'incorrect_risk_assessment', 'explanation_unclear', "
            "'recommendation_not_helpful')",
            name="ck_feedback_records_type",
        ),
        CheckConstraint(
            "perceived_risk IS NULL OR perceived_risk IN ('LOW_OBSERVED_RISK', "
            "'MEDIUM_RISK', 'HIGH_RISK', 'INSUFFICIENT_EVIDENCE')",
            name="ck_feedback_records_perceived_risk",
        ),
        CheckConstraint(
            "review_status IN ('pending', 'reviewed', 'dismissed', 'needs_investigation')",
            name="ck_feedback_records_review_status",
        ),
        CheckConstraint(
            "review_outcome IS NULL OR review_outcome IN "
            "('accepted', 'rejected', 'inconclusive', 'dismissed', 'needs_investigation')",
            name="ck_feedback_records_review_outcome",
        ),
        CheckConstraint(
            "consent_given IS TRUE",
            name="ck_feedback_records_consent_given",
        ),
        Index("ix_feedback_records_review_status", "review_status"),
        Index("ix_feedback_records_created_at", "created_at"),
        Index("ix_feedback_records_reviewer_id", "reviewer_id"),
    )

    feedback_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    analysis_id: Mapped[UUID] = mapped_column(
        ForeignKey(
            "analysis_records.analysis_id",
            name="fk_feedback_records_analysis_id_analysis_records",
            ondelete="RESTRICT",
        ),
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    feedback_type: Mapped[str] = mapped_column(String(40), nullable=False)
    perceived_risk: Mapped[str | None] = mapped_column(String(32), nullable=True)
    consent_given: Mapped[bool] = mapped_column(Boolean, nullable=False)
    review_status: Mapped[str] = mapped_column(
        String(16), nullable=False, default="pending", server_default="pending"
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    reviewer_id: Mapped[UUID | None] = mapped_column(
        ForeignKey(
            "admin_users.admin_id",
            name="fk_feedback_records_reviewer_id_admin_users",
            ondelete="SET NULL",
        ),
        nullable=True,
    )
    review_outcome: Mapped[str | None] = mapped_column(String(16), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )
