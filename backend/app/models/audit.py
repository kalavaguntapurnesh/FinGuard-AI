"""Append-only application audit events without request payloads."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, String, Uuid, event, func
from sqlalchemy.orm import Mapped, mapped_column

from backend.app.models.base import Base, JSON_VALUE


class AuditEvent(Base):
    __tablename__ = "audit_events"
    __table_args__ = (
        CheckConstraint(
            "outcome IN ('success', 'failure', 'rejected', 'unavailable')",
            name="ck_audit_events_outcome",
        ),
        Index("ix_audit_events_created_at", "created_at"),
        Index("ix_audit_events_target", "target_type", "target_identifier"),
        Index("ix_audit_events_actor_identifier", "actor_identifier"),
    )

    event_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    event_type: Mapped[str] = mapped_column(String(64), nullable=False)
    actor_identifier: Mapped[UUID | None] = mapped_column(
        ForeignKey(
            "admin_users.admin_id",
            name="fk_audit_events_actor_identifier_admin_users",
            ondelete="SET NULL",
        ),
        nullable=True,
    )
    target_type: Mapped[str] = mapped_column(String(32), nullable=False)
    target_identifier: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    outcome: Mapped[str] = mapped_column(String(16), nullable=False)
    metadata_json: Mapped[dict[str, str | int | float | bool | None]] = mapped_column(
        "metadata", JSON_VALUE, nullable=False, default=dict
    )


@event.listens_for(AuditEvent, "before_update")
def reject_audit_update(mapper, connection, target) -> None:
    raise ValueError("Audit events are append-only.")


@event.listens_for(AuditEvent, "before_delete")
def reject_audit_delete(mapper, connection, target) -> None:
    raise ValueError("Audit events are append-only.")
