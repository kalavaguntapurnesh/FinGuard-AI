from __future__ import annotations

import json
import socket
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.app.core.config import Settings
from backend.app.core.lifespan import load_analysis_service
from backend.app.main import create_app

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def client():
    with TestClient(create_app()) as test_client:
        yield test_client


def test_root_health_ready_docs_and_openapi(client):
    assert client.get("/").json()["name"] == "FinGuard AI"
    assert client.get("/health").json() == {"status": "alive"}
    assert client.get("/ready").json()["status"] == "ready"
    assert client.get("/docs").status_code == 200
    assert client.get("/redoc").status_code == 200
    spec = client.get("/openapi.json").json()
    assert "/api/v1/analyse" in spec["paths"]
    assert "/api/v1/feedback" in spec["paths"]
    assert any(path.startswith("/api/v1/admin/") for path in spec["paths"])
    assert "/api/v1/model/info" in spec["paths"]
    assert "/api/v1/risk/info" in spec["paths"]
    assert "ErrorResponse" in (
        spec["paths"]["/api/v1/analyse"]["post"]["responses"]["413"]["content"]
        ["application/json"]["schema"]["$ref"]
    )
    assert "ReadinessResponse" in (
        spec["paths"]["/ready"]["get"]["responses"]["503"]["content"]
        ["application/json"]["schema"]["$ref"]
    )


def test_analysis_returns_typed_privacy_safe_result_and_request_id(client):
    message = (
        "Fictional Northstar Bank: account suspended. Verify at "
        "https://reserved.example/check and send sample OTP 735941."
    )
    response = client.post("/api/v1/analyse", json={"message": message})
    body = response.json()

    assert response.status_code == 200
    assert body["request_id"] == response.headers["x-request-id"]
    assert body["analysis_status"] == "completed"
    assert body["financial_risk"]["risk_level"] in {
        "LOW_OBSERVED_RISK",
        "MEDIUM_RISK",
        "HIGH_RISK",
        "INSUFFICIENT_EVIDENCE",
    }
    assert body["financial_risk"]["risk_index_is_probability"] is False
    assert body["spam_classification"]["score_type"] == "uncalibrated_probability"
    serialized = response.text
    assert message not in serialized
    assert "reserved.example" not in serialized
    assert "735941" not in serialized
    assert all("feature" not in item for item in body["model_explanation"]["positive_contributions"])


def test_api_results_match_direct_analysis_service(client):
    from ml.inference.predictor import SmsSpamPredictor
    from ml.risk_engine.analysis_service import AnalysisService

    message = "Fictional Northstar Bank says review an account alert in the official app."
    direct = AnalysisService(SmsSpamPredictor.load(), ROOT).analyse(message)
    via_api = client.post("/api/v1/analyse", json={"message": message}).json()
    assert via_api["spam_classification"]["prediction"] == direct["spam_classification"]["prediction"]
    assert via_api["spam_classification"]["score"] == pytest.approx(
        direct["spam_classification"]["score"]
    )
    assert via_api["financial_risk"] == direct["financial_risk"]
    assert via_api["financial_indicators"] == direct["financial_indicators"]
    assert via_api["url_analysis"] == direct["url_analysis"]
    assert via_api["recommendations"] == direct["recommendations"]


def test_model_and_risk_information_are_privacy_safe(client):
    model = client.get("/api/v1/model/info")
    risk = client.get("/api/v1/risk/info")

    assert model.status_code == 200
    assert model.json()["classification_threshold"] == 0.5
    assert model.json()["score_type"] == "uncalibrated_probability"
    assert "vocabulary" not in model.text.casefold()
    assert "character fragments" not in model.text.casefold()
    assert str(ROOT) not in model.text
    assert risk.status_code == 200
    assert risk.json()["risk_engine_version"] == "phase4-refined-risk-v1"
    assert "not a statistical probability" in risk.json()["scoring_explanation"]


@pytest.mark.parametrize(
    ("payload", "status"),
    [
        ({"message": ""}, 422),
        ({"message": "  \r\n "}, 422),
        ({"message": 17}, 422),
        ({"message": "x" * 2001}, 422),
        ({"message": "hello", "extra": "unexpected"}, 422),
    ],
)
def test_invalid_analysis_payloads_are_rejected_without_echo(client, payload, status):
    response = client.post("/api/v1/analyse", json=payload)
    assert response.status_code == status
    assert "request_id" in response.json()["error"]
    assert "unexpected" not in response.text
    assert "x" * 100 not in response.text


def test_malformed_json_and_unsupported_content_type_are_controlled(client):
    malformed = client.post(
        "/api/v1/analyse",
        content=b'{"message":',
        headers={"content-type": "application/json"},
    )
    unsupported = client.post(
        "/api/v1/analyse",
        content="message",
        headers={"content-type": "text/plain"},
    )
    assert malformed.status_code == 400
    assert malformed.json()["error"]["code"] == "MALFORMED_JSON"
    assert unsupported.status_code == 415


def test_oversized_request_is_rejected(client):
    response = client.post(
        "/api/v1/analyse",
        content=json.dumps({"message": "x" * 20000}),
        headers={"content-type": "application/json"},
    )
    assert response.status_code == 413
    assert response.json()["error"]["code"] == "REQUEST_TOO_LARGE"


def test_unicode_and_malformed_url_inputs_are_accepted_offline(client, monkeypatch):
    def fail_network(*args, **kwargs):
        raise AssertionError("Analysis attempted network access.")

    monkeypatch.setattr(socket, "getaddrinfo", fail_network)
    monkeypatch.setattr(socket, "create_connection", fail_network)
    monkeypatch.setattr(urllib.request, "urlopen", fail_network)
    response = client.post(
        "/api/v1/analyse",
        json={"message": "Fictional Bank通知: account alert at https://[::1"},
    )
    assert response.status_code == 200
    assert response.json()["url_analysis"]["features"]["malformed_url_indicator"] == 1


def test_unavailable_runtime_returns_readiness_and_analysis_503():
    def fail_loader(settings):
        raise ValueError("private internal diagnostic")

    with TestClient(create_app(runtime_loader=fail_loader)) as unavailable:
        ready = unavailable.get("/ready")
        analysis = unavailable.post(
            "/api/v1/analyse", json={"message": "A fictional notification."}
        )
    assert ready.status_code == 503
    assert ready.json() == {
        "status": "not_ready",
        "components": {
            "model": "unavailable",
            "risk_engine": "unavailable",
            "database": "disabled",
            "persistence": "disabled",
        },
    }
    assert analysis.status_code == 503
    assert analysis.json()["error"]["code"] == "ANALYSIS_UNAVAILABLE"
    assert "private internal diagnostic" not in analysis.text


def test_unexpected_analysis_failure_is_sanitized():
    class FailingAnalysis:
        def analyse(self, message):
            raise RuntimeError("sensitive internal detail")

    with TestClient(
        create_app(runtime_loader=lambda _: FailingAnalysis())
    ) as failing:
        response = failing.post(
            "/api/v1/analyse",
            json={"message": "A fictional input."},
        )
    assert response.status_code == 500
    assert response.json()["error"]["code"] == "ANALYSIS_FAILED"
    assert "sensitive internal detail" not in response.text


def test_soft_analysis_budget_returns_unavailable_without_success_fallback():
    class SlowAnalysis:
        def analyse(self, message):
            time.sleep(0.03)
            return {"would_be": "a result"}

    settings = Settings(request_timeout_seconds=0.01)
    with TestClient(create_app(settings=settings, runtime_loader=lambda _: SlowAnalysis())) as slow:
        response = slow.post(
            "/api/v1/analyse", json={"message": "A fictional message."}
        )
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "ANALYSIS_TIMEOUT"


def test_model_checksum_mismatch_keeps_service_unready(monkeypatch):
    from backend.app.core import lifespan

    monkeypatch.setattr(lifespan, "MODEL_SHA256", "0" * 64)
    with TestClient(create_app()) as unavailable:
        assert unavailable.get("/ready").status_code == 503
        assert unavailable.post(
            "/api/v1/analyse", json={"message": "Fictional message."}
        ).status_code == 503


def test_cors_is_restricted_and_security_headers_are_set(client):
    allowed = client.get(
        "/health", headers={"origin": "http://localhost:5173"}
    )
    denied = client.get(
        "/health", headers={"origin": "https://unexpected.example"}
    )
    assert allowed.headers["access-control-allow-origin"] == "http://localhost:5173"
    assert "access-control-allow-origin" not in denied.headers
    assert allowed.headers["x-content-type-options"] == "nosniff"
    assert allowed.headers["x-frame-options"] == "DENY"
    assert allowed.headers["cache-control"] == "no-store"


def test_cors_preflight_is_limited_to_configured_origin_and_methods(client):
    allowed = client.options(
        "/api/v1/analyse",
        headers={
            "origin": "http://localhost:5173",
            "access-control-request-method": "POST",
        },
    )
    denied = client.options(
        "/api/v1/analyse",
        headers={
            "origin": "https://unexpected.example",
            "access-control-request-method": "POST",
        },
    )
    assert allowed.status_code == 200
    assert allowed.headers["access-control-allow-origin"] == "http://localhost:5173"
    assert "access-control-allow-origin" not in denied.headers


def test_cors_wildcard_is_rejected():
    with pytest.raises(ValueError, match="wildcard"):
        Settings(cors_origins="*")


def test_database_urls_require_loopback_postgresql_with_psycopg3():
    with pytest.raises(ValueError, match="loopback"):
        Settings(database_url="postgresql+psycopg://db.example/finguard")
    with pytest.raises(ValueError, match="Psycopg 3"):
        Settings(database_url="postgresql://user:pass@127.0.0.1/finguard")
    Settings(
        app_env="container",
        database_url="postgresql+psycopg://finguard_app:secret@postgres:5432/finguard",
    )
    with pytest.raises(ValueError, match="loopback"):
        Settings(
            app_env="container",
            test_database_url="postgresql+psycopg://user:pass@postgres:5432/finguard_test",
        )


def test_configured_api_prefix_is_applied_to_all_analysis_routes():
    settings = Settings(api_prefix="/local/v7")
    with TestClient(create_app(settings=settings)) as custom:
        assert custom.get("/local/v7/model/info").status_code == 200
        assert custom.get("/api/v1/model/info").status_code == 404


def test_privacy_safe_logs_and_request_identifiers(client, capsys):
    private_marker = "PRIVATE-OTP-921734"
    response = client.post(
        "/api/v1/analyse",
        json={"message": f"Fictional message includes {private_marker}."},
    )
    output = capsys.readouterr().err
    assert response.status_code == 200
    assert private_marker not in output
    assert private_marker not in response.text
    assert response.headers["x-request-id"] == response.json()["request_id"]


def test_concurrent_requests_have_isolated_request_state(client):
    payloads = [
        {"message": f"Fictional Northstar notification number {number}."}
        for number in range(5)
    ]
    with ThreadPoolExecutor(max_workers=5) as executor:
        responses = list(
            executor.map(
                lambda payload: client.post("/api/v1/analyse", json=payload),
                payloads,
            )
        )
    assert all(response.status_code == 200 for response in responses)
    ids = {response.json()["request_id"] for response in responses}
    assert len(ids) == len(payloads)
    assert all(response.json()["analysis_status"] == "completed" for response in responses)


def test_analysis_concurrency_limit_rejects_excess_work(client):
    from concurrent.futures import ThreadPoolExecutor

    active_service = client.app.state.analysis_service
    active_semaphore = client.app.state.analysis_semaphore
    entered = threading.Event()
    release = threading.Event()

    class BlockingAnalysis:
        def analyse(self, message):
            entered.set()
            if not release.wait(timeout=5):
                raise TimeoutError("Test did not release blocked analysis.")
            return active_service.analyse(message)

    client.app.state.analysis_service = BlockingAnalysis()
    client.app.state.analysis_semaphore = threading.BoundedSemaphore(1)
    try:
        with ThreadPoolExecutor(max_workers=1) as executor:
            pending = executor.submit(
                client.post,
                "/api/v1/analyse",
                json={"message": "First fictional analysis."},
            )
            assert entered.wait(timeout=5)
            busy = client.post(
                "/api/v1/analyse",
                json={"message": "Second fictional analysis."},
            )
            release.set()
            completed = pending.result(timeout=10)
        assert busy.status_code == 503
        assert busy.json()["error"]["code"] == "ANALYSIS_CAPACITY_EXCEEDED"
        assert completed.status_code == 200
    finally:
        release.set()
        client.app.state.analysis_service = active_service
        client.app.state.analysis_semaphore = active_semaphore


def test_settings_paths_resolve_from_project_root():
    settings = Settings()
    assert settings.resolve_project_path(settings.model_artifact_path).is_file()
    assert settings.request_timeout_seconds == 15
    assert settings.max_concurrent_analyses == 8


def test_runtime_rejects_noncanonical_risk_and_indicator_paths():
    with pytest.raises(ValueError, match="risk configuration path"):
        load_analysis_service(Settings(risk_config_path=Path("configs/untrusted.yaml")))
    with pytest.raises(ValueError, match="indicator configuration path"):
        load_analysis_service(
            Settings(indicator_config_path=Path("configs/untrusted.yaml"))
        )


def test_runtime_rejects_noncanonical_model_metadata_path():
    with pytest.raises(ValueError, match="metadata path"):
        load_analysis_service(
            Settings(model_metadata_path=Path("models/untrusted_metadata.json"))
        )


def test_runtime_loads_model_and_risk_once():
    from backend.app.core.lifespan import load_analysis_service

    service = load_analysis_service(Settings())
    assert service.model_metadata["pipeline_sha256"] == (
        "c4ecdb4a09a260c74819baea567d145118a639e3756c3b0de151c1f7c46fce6d"
    )
    assert service.risk_engine_version == "phase4-refined-risk-v1"


def test_runtime_loads_frozen_phase7_2_configs_and_phase7_3_categories():
    settings = Settings(
        risk_config_path=Path("configs/phase7_2_refined_risk_v1.yaml"),
        indicator_config_path=Path(
            "configs/financial_indicators_phase7_2_candidate.yaml"
        ),
    )
    service = load_analysis_service(settings)

    assert service.risk_engine_version == "phase7_2-refined-risk-v1"
    assert service.indicator_catalogue_version == (
        "financial-indicators-phase7_2-candidate-v1"
    )
    assert service.risk_config_sha256 == (
        "cb88aa809f0d889ecafd9a37e47cc00e4b1aa3adba7769b068872f26af2a818b"
    )
    result = service.analyse(
        "Fictional example: verify the account at https://example.com/check today."
    )
    assert result["financial_threat_categories"]["mapping_version"] == (
        "financial-threat-categories-v1"
    )
