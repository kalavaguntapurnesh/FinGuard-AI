"""Privacy-minimised analysis metadata."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from backend.app.models.base import Base, JSON_VALUE


class AnalysisRecord(Base):
    __tablename__ = "analysis_records"
    __table_args__ = (
        CheckConstraint(
            "risk_level IN ('LOW_OBSERVED_RISK', 'MEDIUM_RISK', 'HIGH_RISK', "
            "'INSUFFICIENT_EVIDENCE')",
            name="ck_analysis_records_risk_level",
        ),
        CheckConstraint(
            "risk_index IS NULL OR (risk_index >= 0 AND risk_index <= 100)",
            name="ck_analysis_records_risk_index",
        ),
        CheckConstraint(
            "spam_prediction IS NULL OR spam_prediction IN ('spam', 'ham')",
            name="ck_analysis_records_spam_prediction",
        ),
        CheckConstraint(
            "spam_score IS NULL OR (spam_score >= 0 AND spam_score <= 1)",
            name="ck_analysis_records_spam_score",
        ),
        CheckConstraint(
            "processing_duration_ms >= 0",
            name="ck_analysis_records_processing_duration",
        ),
        Index("ix_analysis_records_created_at", "created_at"),
        Index("ix_analysis_records_risk_level", "risk_level"),
        Index("ix_analysis_records_model_version", "model_version_id"),
    )

    analysis_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    request_identifier: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    analysis_status: Mapped[str] = mapped_column(String(32), nullable=False)
    risk_level: Mapped[str] = mapped_column(String(32), nullable=False)
    risk_index: Mapped[int | None] = mapped_column(Integer, nullable=True)
    spam_prediction: Mapped[str | None] = mapped_column(String(8), nullable=True)
    spam_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    spam_score_type: Mapped[str] = mapped_column(String(64), nullable=False)
    model_version_id: Mapped[UUID] = mapped_column(
        ForeignKey(
            "model_versions.model_version_id",
            name="fk_analysis_records_model_version_id_model_versions",
            ondelete="RESTRICT",
        ),
        nullable=False,
    )
    risk_configuration_version: Mapped[str] = mapped_column(String(100), nullable=False)
    processing_duration_ms: Mapped[float] = mapped_column(Float, nullable=False)
    financial_indicator_ids: Mapped[list[str]] = mapped_column(
        JSON_VALUE, nullable=False, default=list
    )
    threat_category_ids: Mapped[list[str]] = mapped_column(
        JSON_VALUE, nullable=False, default=list
    )
    threat_category_mapping_version: Mapped[str | None] = mapped_column(
        String(100), nullable=True
    )
    feedback_capability_digest: Mapped[str | None] = mapped_column(
        String(64), nullable=True, unique=True
    )
    feedback_capability_expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
