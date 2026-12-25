"""Append-only audit event insert operation."""

from __future__ import annotations

from uuid import uuid4

from sqlalchemy.orm import Session

from backend.app.models.audit import AuditEvent


def append_audit_event(
    session: Session,
    *,
    event_type: str,
    target_type: str,
    target_identifier,
    outcome: str,
    metadata: dict[str, str | int | float | bool | None],
    actor_identifier=None,
) -> AuditEvent:
    event = AuditEvent(
        event_id=uuid4(),
        event_type=event_type,
        actor_identifier=actor_identifier,
        target_type=target_type,
        target_identifier=target_identifier,
        outcome=outcome,
        metadata_json=metadata,
    )
    session.add(event)
    session.flush()
    return event
