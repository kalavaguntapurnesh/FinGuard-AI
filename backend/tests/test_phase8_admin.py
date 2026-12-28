from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from backend.app.core.admin_auth import hash_password
from backend.app.core.config import Settings
from backend.app.main import create_app
from backend.app.models.admin import AdminUser
from backend.app.models.admin_session import AdminSession
from backend.app.models.audit import AuditEvent
from backend.app.models.feedback import FeedbackRecord
from backend.app.models.analysis import AnalysisRecord
from backend.app.models.model_version import ModelVersion


@pytest.fixture()
def admin_client():
    settings = Settings()
    database_url = settings.test_database_url
    if not database_url:
        pytest.skip("TEST_DATABASE_URL is not configured.")
    test_settings = Settings(
        database_enabled=True,
        database_url=database_url,
        test_database_url=database_url,
        analysis_persistence_policy="best_effort",
    )
    with TestClient(create_app(settings=test_settings)) as client:
        runtime = client.app.state.database_runtime
        if runtime is None:
            pytest.fail("PostgreSQL test database is unavailable.")
        with runtime.session_factory.begin() as session:
            existing = session.scalar(
                select(AdminUser).where(AdminUser.username == "phase8_test_admin")
            )
            if existing is None:
                session.add(
                    AdminUser(
                        admin_id=uuid4(),
                        username="phase8_test_admin",
                        password_hash=hash_password("phase8-test-password"),
                        role="administrator",
                        is_active=True,
                    )
                )
            elif not existing.is_active:
                existing.is_active = True
                existing.password_hash = hash_password("phase8-test-password")
        yield client


def _login(client):
    response = client.post(
        "/api/v1/admin/auth/login",
        json={
            "username": "phase8_test_admin",
            "password": "phase8-test-password",
        },
    )
    assert response.status_code == 200
    return response.json()["access_token"]


def test_admin_login_me_logout_and_revocation(admin_client):
    token = _login(admin_client)
    headers = {"Authorization": f"Bearer {token}"}
    assert admin_client.get("/api/v1/admin/auth/me", headers=headers).status_code == 200
    assert admin_client.post("/api/v1/admin/auth/logout", headers=headers).json() == {
        "logged_out": True
    }
    assert admin_client.get("/api/v1/admin/auth/me", headers=headers).status_code == 401


def test_admin_protected_routes_reject_missing_or_invalid_tokens(admin_client):
    assert admin_client.get("/api/v1/admin/overview").status_code == 401
    assert admin_client.get(
        "/api/v1/admin/overview",
        headers={"Authorization": "Bearer invalid-token"},
    ).status_code == 401


def test_invalid_login_is_generic_and_rate_limited(admin_client):
    for _ in range(5):
        response = admin_client.post(
            "/api/v1/admin/auth/login",
            json={
                "username": "phase8_test_admin",
                "password": "wrong-password",
            },
        )
        assert response.status_code == 401
    limited = admin_client.post(
        "/api/v1/admin/auth/login",
        json={
            "username": "phase8_test_admin",
            "password": "wrong-password",
        },
    )
    assert limited.status_code == 429


def test_admin_overview_categories_performance_and_health(admin_client):
    token = _login(admin_client)
    headers = {"Authorization": f"Bearer {token}"}
    overview = admin_client.get(
        "/api/v1/admin/overview?time_range=24h",
        headers=headers,
    )
    assert overview.status_code == 200
    assert "persisted_analysis_count" in overview.json()
    assert admin_client.get(
        "/api/v1/admin/risk-analytics?time_range=24h",
        headers=headers,
    ).status_code == 200
    assert admin_client.get(
        "/api/v1/admin/categories?time_range=24h",
        headers=headers,
    ).status_code == 200
    assert admin_client.get(
        "/api/v1/admin/performance?time_range=24h",
        headers=headers,
    ).status_code == 200
    assert admin_client.get(
        "/api/v1/admin/system-health",
        headers=headers,
    ).status_code == 200


def test_every_protected_admin_endpoint_rejects_missing_auth(admin_client):
    protected = [
        ("GET", "/api/v1/admin/auth/me"),
        ("POST", "/api/v1/admin/auth/logout"),
        ("GET", "/api/v1/admin/overview"),
        ("GET", "/api/v1/admin/risk-analytics"),
        ("GET", "/api/v1/admin/categories"),
        ("GET", "/api/v1/admin/performance"),
        ("GET", "/api/v1/admin/system-health"),
        ("GET", "/api/v1/admin/feedback"),
        ("PATCH", "/api/v1/admin/feedback/00000000-0000-4000-8000-000000000001"),
    ]
    for method, path in protected:
        kwargs = {}
        if method == "PATCH":
            kwargs["json"] = {
                "review_status": "reviewed",
                "review_outcome": "inconclusive",
            }
        response = admin_client.request(method, path, **kwargs)
        assert response.status_code == 401


def test_expired_admin_session_is_rejected(admin_client):
    runtime = admin_client.app.state.database_runtime
    token = "expired-phase8-verification-token"
    digest = __import__("hashlib").sha256(token.encode("ascii")).hexdigest()
    with runtime.session_factory.begin() as session:
        admin = session.scalar(
            select(AdminUser).where(AdminUser.username == "phase8_test_admin")
        )
        existing = session.scalar(
            select(AdminSession).where(AdminSession.token_digest == digest)
        )
        if existing is None:
            session.add(
                AdminSession(
                    session_id=uuid4(),
                    admin_id=admin.admin_id,
                    token_digest=digest,
                    expires_at=datetime.now(timezone.utc) - timedelta(minutes=1),
                )
            )
        else:
            existing.expires_at = datetime.now(timezone.utc) - timedelta(minutes=1)
            existing.revoked_at = None
    headers = {"Authorization": f"Bearer {token}"}
    response = admin_client.get("/api/v1/admin/auth/me", headers=headers)
    assert response.status_code == 401


def test_known_p95_and_error_rate_calculations(admin_client):
    from backend.app.api.routes.admin import _http_telemetry, _latency

    latency = _latency([10.0, 20.0, 30.0, 40.0, 100.0])
    assert latency.sample_count == 5
    assert latency.median_ms == 30.0
    assert abs(latency.p95_ms - 88.0) < 1e-9

    class State:
        http_telemetry = {
            "durations": [10.0] * 20,
            "status_counts": {"200": 19, "500": 1},
            "success_count": 19,
            "failed_count": 1,
        }

    class App:
        state = State()

    telemetry = _http_telemetry(App())
    assert telemetry.error_rate == 0.05
    assert telemetry.status_counts == {"200": 19, "500": 1}
    assert telemetry.resets_on_restart is True


def test_error_rate_warning_threshold_boundary(admin_client):
    from backend.app.api.routes.admin import _http_telemetry

    telemetry = _http_telemetry(
        type(
            "App",
            (),
            {
                "state": type(
                    "State",
                    (),
                    {
                        "http_telemetry": {
                            "durations": [100.0] * 20,
                            "status_counts": {"200": 18, "500": 2},
                            "success_count": 18,
                            "failed_count": 2,
                        },
                    },
                )()
            },
        )()
    )
    assert telemetry.error_rate == 0.10


def test_performance_warnings_with_known_samples(admin_client):
    token = _login(admin_client)
    headers = {"Authorization": f"Bearer {token}"}
    runtime = admin_client.app.state.database_runtime

    with runtime.session_factory.begin() as session:
        model_version = session.scalar(select(ModelVersion).limit(1))
        if model_version is None:
            pytest.fail("A model version is required for persisted latency fixtures.")
        for index in range(20):
            session.add(
                AnalysisRecord(
                    analysis_id=uuid4(),
                    request_identifier=f"phase8-known-latency-{uuid4()}",
                    analysis_status="completed",
                    risk_level="LOW_OBSERVED_RISK",
                    risk_index=10,
                    spam_prediction="ham",
                    spam_score=0.2,
                    spam_score_type="uncalibrated_probability",
                    model_version_id=model_version.model_version_id,
                    risk_configuration_version="phase4-refined-risk-v1",
                    processing_duration_ms=1000.0 + (index * 10.0),
                    financial_indicator_ids=[],
                )
            )

    admin_client.app.state.http_telemetry = {
        "durations": [100.0] * 20,
        "status_counts": {"200": 18, "500": 2},
        "success_count": 18,
        "failed_count": 2,
    }
    response = admin_client.get(
        "/api/v1/admin/performance?time_range=24h",
        headers=headers,
    )
    assert response.status_code == 200
    alerts = {item["code"]: item for item in response.json()["alerts"]}
    assert "ANALYSIS_P95_LATENCY" in alerts
    assert "HTTP_ERROR_RATE" in alerts


def test_database_and_model_unavailable_health_states(admin_client):
    runtime = admin_client.app.state.database_runtime
    token = _login(admin_client)
    headers = {"Authorization": f"Bearer {token}"}

    runtime.check_connectivity = lambda: False
    admin_client.app.state.model_ready = False
    response = admin_client.get("/api/v1/admin/system-health", headers=headers)
    assert response.status_code == 200
    body = response.json()
    assert body["overall_status"] == "unavailable"
    components = {item["name"]: item["status"] for item in body["components"]}
    assert components["PostgreSQL database"] == "unavailable"
    assert components["Historical SMS model"] == "unavailable"

    admin_client.app.state.model_ready = True
    runtime.check_connectivity = lambda: True


def test_admin_responses_schema_has_no_raw_content_or_secrets(admin_client):
    token = _login(admin_client)
    headers = {"Authorization": f"Bearer {token}"}
    for path in (
        "/api/v1/admin/overview",
        "/api/v1/admin/risk-analytics",
        "/api/v1/admin/categories",
        "/api/v1/admin/performance",
        "/api/v1/admin/system-health",
        "/api/v1/admin/feedback",
        "/api/v1/admin/auth/me",
    ):
        response = admin_client.get(path, headers=headers)
        assert response.status_code == 200
        text = str(response.json()).lower()
        for forbidden in (
            "raw_message",
            "raw_url",
            "password_hash",
            "feedback_capability",
            "token_digest",
            "database_url",
        ):
            assert forbidden not in text


def test_administrator_credentials_are_not_plaintext_in_database(admin_client):
    runtime = admin_client.app.state.database_runtime
    with runtime.session() as session:
        admin = session.scalar(
            select(AdminUser).where(AdminUser.username == "phase8_test_admin")
        )
        assert admin.password_hash.startswith("pbkdf2_sha256$")
        assert "phase8-test-password" not in admin.password_hash


def test_feedback_review_persists_and_writes_audit_metadata(admin_client):
    token = _login(admin_client)
    headers = {"Authorization": f"Bearer {token}"}
    admin = admin_client.get("/api/v1/admin/auth/me", headers=headers).json()

    analysis = admin_client.post(
        "/api/v1/analyse",
        json={"message": "Fictional bank account review; verify independently."},
    )
    assert analysis.status_code == 200
    body = analysis.json()
    analysis_id = body["analysis_id"]
    capability = body["feedback_capability"]

    submitted = admin_client.post(
        "/api/v1/feedback",
        json={
            "analysis_id": analysis_id,
            "capability_token": capability,
            "feedback_type": "unsure",
            "perceived_risk": "MEDIUM_RISK",
            "consent": True,
        },
    )
    assert submitted.status_code == 202
    feedback_id = submitted.json()["feedback_id"]

    reviewed = admin_client.patch(
        f"/api/v1/admin/feedback/{feedback_id}",
        headers=headers,
        json={
            "review_status": "reviewed",
            "review_outcome": "inconclusive",
        },
    )
    assert reviewed.status_code == 200
    reviewed_body = reviewed.json()
    assert reviewed_body["review_status"] == "reviewed"
    assert reviewed_body["review_outcome"] == "inconclusive"
    assert reviewed_body["reviewer_id"] == admin["admin_id"]

    runtime = admin_client.app.state.database_runtime
    with runtime.session() as session:
        feedback = session.get(FeedbackRecord, __import__("uuid").UUID(feedback_id))
        assert feedback.review_status == "reviewed"
        assert feedback.review_outcome == "inconclusive"
        audit = session.scalars(
            select(AuditEvent).where(
                AuditEvent.target_identifier == __import__("uuid").UUID(feedback_id)
            )
        ).all()
        assert audit
        assert audit[-1].metadata_json["review_status"] == "reviewed"
