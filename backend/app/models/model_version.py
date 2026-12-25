"""Registered, locally verified model and risk-policy provenance."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import CheckConstraint, DateTime, Float, String, UniqueConstraint, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column

from backend.app.models.base import Base


class ModelVersion(Base):
    __tablename__ = "model_versions"
    __table_args__ = (
        UniqueConstraint(
            "artifact_sha256",
            "risk_configuration_sha256",
            name="uq_model_versions_artifact_risk",
        ),
        CheckConstraint(
            "classification_threshold >= 0 AND classification_threshold <= 1",
            name="ck_model_versions_threshold",
        ),
    )

    model_version_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    model_identifier: Mapped[str] = mapped_column(String(100), nullable=False)
    algorithm: Mapped[str] = mapped_column(String(100), nullable=False)
    artifact_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    risk_configuration_version: Mapped[str] = mapped_column(String(100), nullable=False)
    risk_configuration_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    classification_threshold: Mapped[float] = mapped_column(Float, nullable=False)
    score_type: Mapped[str] = mapped_column(String(64), nullable=False)
    registered_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
