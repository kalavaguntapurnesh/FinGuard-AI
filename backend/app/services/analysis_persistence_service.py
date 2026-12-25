"""Persist only derived analysis metadata and issue a short-lived capability."""

from __future__ import annotations

import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy.orm import Session

from backend.app.core.artifact_integrity import MODEL_SHA256, RISK_CONFIG_SHA256
from backend.app.models.model_version import ModelVersion
from backend.app.repositories.analysis_repository import (
    create_analysis_record,
    ensure_model_version,
)


def create_feedback_capability() -> tuple[str, str, datetime]:
    token = secrets.token_urlsafe(32)
    digest = hashlib.sha256(token.encode("ascii")).hexdigest()
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=15)
    return token, digest, expires_at


def persist_analysis(
    session: Session,
    *,
    service,
    request_identifier: str,
    result: dict,
    capability_digest: str,
    capability_expires_at: datetime,
) -> UUID:
    version: ModelVersion = ensure_model_version(
        session,
        service.model_metadata,
        service.risk_engine_version,
        MODEL_SHA256,
        RISK_CONFIG_SHA256,
    )
    record = create_analysis_record(
        session,
        request_identifier=request_identifier,
        result=result,
        model_version_id=version.model_version_id,
        capability_digest=capability_digest,
        capability_expires_at=capability_expires_at,
    )
    return record.analysis_id
