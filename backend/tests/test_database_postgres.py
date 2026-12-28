"""PostgreSQL integration checks; set TEST_DATABASE_URL to a disposable *_test DB."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import inspect, select, text
from sqlalchemy.exc import IntegrityError

from backend.app.core.config import Settings
from backend.app.main import create_app
from backend.app.models import AnalysisRecord, AuditEvent, FeedbackRecord, ModelVersion
from backend.app.schemas.analysis import AnalysisResponse
from backend.app.schemas.feedback import FeedbackRequest


@pytest.fixture(scope="module")
def postgres_client():
    settings = Settings()
    database_url = settings.test_database_url
    if not database_url:
        pytest.skip("TEST_DATABASE_URL is not configured.")
    if not database_url.rsplit("/", 1)[-1].endswith("_test"):
        pytest.fail("PostgreSQL integration tests require a *_test database.")
    test_settings = Settings(
        database_enabled=True,
        database_url=database_url,
        test_database_url=database_url,
        analysis_persistence_policy="best_effort",
    )
    with TestClient(create_app(settings=test_settings)) as client:
        runtime = client.app.state.database_runtime
        if runtime is None or not client.app.state.database_schema_ready:
            pytest.fail("PostgreSQL test database or migrated schema is unavailable.")
        yield client


def test_postgres_migrated_schema_and_model_provenance(postgres_client):
    runtime = postgres_client.app.state.database_runtime
    inspector = inspect(runtime.engine)
    assert {
        "admin_users",
        "analysis_records",
        "audit_events",
        "feedback_records",
        "model_versions",
        "admin_sessions",
        "alembic_version",
    }.issubset(set(inspector.get_table_names()))
    columns = {
        column["name"] for column in inspector.get_columns("analysis_records")
    }
    assert not {"message", "raw_message", "url", "raw_url"} & columns
    assert "feedback_capability_digest" in columns
    assert "threat_category_ids" in columns
    assert "threat_category_mapping_version" in columns
    with runtime.engine.connect() as connection:
        version = connection.execute(
            text("SELECT current_setting('server_version_num')::integer")
        ).scalar_one()
        app_role_is_superuser = connection.execute(
            text(
                "SELECT rolsuper FROM pg_roles "
                "WHERE rolname = current_user"
            )
        ).scalar_one()
    assert version >= 160000
    assert app_role_is_superuser is False
    with runtime.session_factory() as session:
        versions = session.scalars(select(ModelVersion)).all()
    assert any(
        version.artifact_sha256
        == "c4ecdb4a09a260c74819baea567d145118a639e3756c3b0de151c1f7c46fce6d"
        for version in versions
    )


def test_analysis_persistence_feedback_capability_and_privacy(
    postgres_client, caplog
):
    message = (
        "Fictional Northstar Credit Union: verify the account at "
        "https://reserved.example/phase6-check; sample OTP 735941."
    )
    response = postgres_client.post("/api/v1/analyse", json={"message": message})
    assert response.status_code == 200
    body = response.json()
    assert body["persistence_status"] == "stored"
    assert body["analysis_id"]
    capability = body["feedback_capability"]
    assert capability and message not in response.text
    assert "reserved.example" not in response.text
    assert "735941" not in response.text
    assert body["feedback_capability"] not in caplog.text
    assert capability not in repr(FeedbackRequest.model_validate({
        "analysis_id": body["analysis_id"],
        "capability_token": capability,
        "feedback_type": "unsure",
        "consent": True,
    }))
    assert capability not in repr(AnalysisResponse.model_validate(body))

    runtime = postgres_client.app.state.database_runtime
    with runtime.session_factory() as session:
        record = session.get(AnalysisRecord, body["analysis_id"])
        assert record is not None
        assert record.feedback_capability_digest == sha256(
            capability.encode("ascii")
        ).hexdigest()
        assert capability not in record.feedback_capability_digest
        assert all(
            token not in str(record)
            for token in (message, "reserved.example", "735941", capability)
        )

    feedback_payload = {
        "analysis_id": body["analysis_id"],
        "capability_token": capability,
        "feedback_type": "unsure",
        "perceived_risk": "MEDIUM_RISK",
        "consent": True,
    }
    accepted = postgres_client.post("/api/v1/feedback", json=feedback_payload)
    assert accepted.status_code == 202
    assert accepted.json()["status"] == "received_for_review"
    assert capability not in accepted.text
    with runtime.session_factory() as session:
        feedback = session.get(FeedbackRecord, accepted.json()["feedback_id"])
        assert feedback is not None
        assert feedback.review_status == "pending"
        assert feedback.feedback_type == "unsure"
        assert feedback.consent_given is True
        assert session.scalar(
            select(AuditEvent).where(
                AuditEvent.target_identifier == feedback.feedback_id,
                AuditEvent.event_type == "feedback_submitted",
            )
        ) is not None

    invalid = dict(feedback_payload, capability_token="x" * 48)
    assert postgres_client.post("/api/v1/feedback", json=invalid).status_code == 403
    non_ascii = dict(feedback_payload, capability_token="é" * 48)
    assert postgres_client.post("/api/v1/feedback", json=non_ascii).status_code == 422
    nonexistent = dict(feedback_payload, analysis_id=str(uuid4()))
    assert postgres_client.post("/api/v1/feedback", json=nonexistent).status_code == 404
    assert postgres_client.post(
        "/api/v1/feedback", json=feedback_payload
    ).status_code == 409
    assert postgres_client.post(
        "/api/v1/feedback",
        json={**feedback_payload, "free_text": message},
    ).status_code == 422


def test_postgres_constraints_and_transaction_rollback(postgres_client):
    runtime = postgres_client.app.state.database_runtime
    with runtime.session_factory() as session:
        version = session.scalar(select(ModelVersion))
        assert version is not None
        version_id = version.model_version_id

    with pytest.raises(IntegrityError):
        with runtime.session_factory.begin() as session:
            session.add(
                AnalysisRecord(
                    analysis_id=uuid4(),
                    request_identifier=f"db-check-{uuid4()}",
                    analysis_status="completed",
                    risk_level="UNRECOGNIZED",
                    risk_index=10,
                    spam_prediction="ham",
                    spam_score=0.2,
                    spam_score_type="uncalibrated_probability",
                    model_version_id=version_id,
                    risk_configuration_version="phase4-refined-risk-v1",
                    processing_duration_ms=1.0,
                    financial_indicator_ids=[],
                )
            )

    audit_id = uuid4()
    with pytest.raises(RuntimeError, match="rollback probe"):
        with runtime.session_factory.begin() as session:
            session.add(
                AuditEvent(
                    event_id=audit_id,
                    event_type="phase6_rollback_probe",
                    target_type="test",
                    target_identifier=None,
                    outcome="success",
                    metadata_json={},
                )
            )
            session.flush()
            raise RuntimeError("rollback probe")
    with runtime.session_factory() as session:
        assert session.get(AuditEvent, audit_id) is None


def test_concurrent_postgres_analysis_writes_are_isolated(postgres_client):
    messages = [
        {"message": f"Fictional Northstar transaction notice reference {index}."}
        for index in range(4)
    ]
    with ThreadPoolExecutor(max_workers=4) as pool:
        responses = list(
            pool.map(
                lambda payload: postgres_client.post(
                    "/api/v1/analyse", json=payload
                ),
                messages,
            )
        )
    assert all(response.status_code == 200 for response in responses)
    bodies = [response.json() for response in responses]
    assert all(body["persistence_status"] == "stored" for body in bodies)
    assert len({body["analysis_id"] for body in bodies}) == len(messages)
    assert len({body["request_id"] for body in bodies}) == len(messages)


def test_concurrent_feedback_submissions_are_single_use(postgres_client):
    response = postgres_client.post(
        "/api/v1/analyse",
        json={"message": "Fictional Northstar message for concurrent feedback."},
    )
    assert response.status_code == 200
    body = response.json()
    payload = {
        "analysis_id": body["analysis_id"],
        "capability_token": body["feedback_capability"],
        "feedback_type": "unsure",
        "consent": True,
    }
    with ThreadPoolExecutor(max_workers=2) as pool:
        responses = list(
            pool.map(
                lambda _: postgres_client.post("/api/v1/feedback", json=payload),
                range(2),
            )
        )
    assert sorted(response.status_code for response in responses) == [202, 409]


def test_expired_feedback_capability_is_rejected(postgres_client):
    response = postgres_client.post(
        "/api/v1/analyse",
        json={"message": "Fictional Northstar notice with an expired token."},
    )
    assert response.status_code == 200
    body = response.json()
    runtime = postgres_client.app.state.database_runtime
    with runtime.session_factory.begin() as session:
        record = session.get(AnalysisRecord, body["analysis_id"])
        assert record is not None
        record.feedback_capability_expires_at = (
            datetime.now(timezone.utc) - timedelta(seconds=1)
        )
    expired = postgres_client.post(
        "/api/v1/feedback",
        json={
            "analysis_id": body["analysis_id"],
            "capability_token": body["feedback_capability"],
            "feedback_type": "unsure",
            "consent": True,
        },
    )
    assert expired.status_code == 403
    assert expired.json()["error"]["code"] == "EXPIRED_FEEDBACK_CAPABILITY"


def test_audit_events_reject_orm_updates_and_deletes(postgres_client):
    runtime = postgres_client.app.state.database_runtime
    audit_id = uuid4()
    with runtime.session_factory.begin() as session:
        session.add(
            AuditEvent(
                event_id=audit_id,
                event_type="phase6_immutability_probe",
                target_type="test",
                target_identifier=None,
                outcome="success",
                metadata_json={"probe": True},
            )
        )
    with pytest.raises(ValueError, match="append-only"):
        with runtime.session_factory.begin() as session:
            event = session.get(AuditEvent, audit_id)
            assert event is not None
            event.outcome = "failure"
    with pytest.raises(ValueError, match="append-only"):
        with runtime.session_factory.begin() as session:
            event = session.get(AuditEvent, audit_id)
            assert event is not None
            session.delete(event)


@pytest.mark.parametrize(
    ("policy", "expected_ready", "expected_analysis"),
    [
        ("best_effort", 200, 200),
        ("required", 503, 503),
    ],
)
def test_database_unavailability_is_degraded_or_fails_closed(
    policy, expected_ready, expected_analysis
):
    settings = Settings(
        database_enabled=True,
        database_url=(
            "postgresql+psycopg://unavailable:unavailable@127.0.0.1:1/finguard_test"
        ),
        analysis_persistence_policy=policy,
        database_connection_timeout_seconds=1,
        database_pool_size=1,
        database_max_overflow=0,
    )
    with TestClient(create_app(settings=settings)) as client:
        ready = client.get("/ready")
        analysis = client.post(
            "/api/v1/analyse",
            json={"message": "Fictional account activity notification."},
        )
    assert ready.status_code == expected_ready
    assert ready.json()["status"] == (
        "degraded" if policy == "best_effort" else "not_ready"
    )
    assert analysis.status_code == expected_analysis
    if policy == "best_effort":
        result = analysis.json()
        assert result["persistence_status"] == "unavailable"
        assert result["analysis_id"] is None
        assert result["feedback_capability"] is None
    else:
        assert analysis.json()["error"]["code"] == "ANALYSIS_PERSISTENCE_UNAVAILABLE"
