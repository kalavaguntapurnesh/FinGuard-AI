from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from sqlalchemy import inspect, select

from backend.app.core.config import Settings
from backend.app.core.database import DatabaseRuntime
from backend.app.models import (
    AnalysisRecord,
    AuditEvent,
    FeedbackRecord,
    ModelVersion,
)
from backend.app.services.retention_service import cleanup_expired_records


@pytest.fixture
def postgres_runtime():
    settings = Settings()
    if not settings.test_database_url:
        pytest.skip("TEST_DATABASE_URL is not configured.")
    test_settings = Settings(
        database_enabled=True,
        database_url=settings.test_database_url,
        test_database_url=settings.test_database_url,
    )
    runtime = DatabaseRuntime(test_settings)
    if not runtime.check_connectivity():
        runtime.dispose()
        pytest.skip("PostgreSQL test database is unavailable.")
    if not inspect(runtime.engine).has_table("analysis_records"):
        runtime.dispose()
        pytest.skip("Run scripts/verify_postgres_migrations.py before PostgreSQL tests.")
    yield runtime
    runtime.dispose()


def test_retention_dry_run_then_explicit_application(postgres_runtime):
    analysis_id = uuid4()
    feedback_id = uuid4()
    cutoff = datetime.now(timezone.utc) - timedelta(days=30)
    expired_at = cutoff - timedelta(days=1)
    with postgres_runtime.session_factory() as session:
        version = session.scalar(select(ModelVersion))
    if version is None:
        pytest.skip("PostgreSQL integration migration/provenance setup is required.")

    with postgres_runtime.session_factory.begin() as session:
        session.add(
            AnalysisRecord(
                analysis_id=analysis_id,
                request_identifier=f"retention-test-{analysis_id}",
                created_at=expired_at,
                analysis_status="completed",
                risk_level="LOW_OBSERVED_RISK",
                risk_index=10,
                spam_prediction="ham",
                spam_score=0.1,
                spam_score_type="uncalibrated_probability",
                model_version_id=version.model_version_id,
                risk_configuration_version="phase4-refined-risk-v1",
                processing_duration_ms=1,
                financial_indicator_ids=[],
            )
        )
        session.flush()
        session.add(
            FeedbackRecord(
                feedback_id=feedback_id,
                analysis_id=analysis_id,
                created_at=cutoff + timedelta(days=1),
                feedback_type="unsure",
                consent_given=True,
                review_status="pending",
            )
        )
        session.flush()
        session.add(
            AuditEvent(
                event_id=uuid4(),
                event_type="feedback_submitted",
                target_type="feedback",
                target_identifier=feedback_id,
                created_at=cutoff + timedelta(days=2),
                outcome="success",
                metadata_json={"review_status": "pending"},
            )
        )

    with postgres_runtime.session_factory.begin() as session:
        dry_run = cleanup_expired_records(session, cutoff=cutoff, apply=False)
    assert dry_run == {
        "analyses": 1,
        "feedback": 1,
        "audit_events": 1,
        "applied": False,
    }
    with postgres_runtime.session_factory() as session:
        assert session.get(AnalysisRecord, analysis_id) is not None
        assert session.get(FeedbackRecord, feedback_id) is not None

    with postgres_runtime.session_factory.begin() as session:
        applied = cleanup_expired_records(session, cutoff=cutoff, apply=True)
    assert applied["applied"] is True
    with postgres_runtime.session_factory() as session:
        assert session.get(AnalysisRecord, analysis_id) is None
        assert session.get(FeedbackRecord, feedback_id) is None
        assert session.scalar(
            select(AuditEvent).where(
                AuditEvent.target_identifier == feedback_id
            )
        ) is None
