import json
from pathlib import Path

import pytest

from ml.inference.predictor import SmsSpamPredictor
from ml.risk_engine.analysis_service import AnalysisService, ModelUnavailableError

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def service():
    return AnalysisService(SmsSpamPredictor.load(), ROOT)


def test_analysis_service_is_json_serializable_and_does_not_return_message_or_url(service):
    message = (
        "Fictional Meridian Bank: verify account at "
        "https://private.example/confirm and reply with sample code."
    )
    result = service.analyse(message)
    serialized = json.dumps(result)

    assert result["schema_version"] == "phase4-analysis-v1"
    assert result["financial_risk"]["risk_index_is_probability"] is False
    assert "private.example" not in serialized
    assert message not in serialized
    assert result["model_explanation"]["method"].startswith("logistic_regression")
    assert result["recommendations"]


def test_missing_model_fails_explicitly():
    with pytest.raises(ModelUnavailableError, match="model is unavailable"):
        AnalysisService(None, ROOT)


def test_service_rejects_invalid_input_before_static_analysis(service):
    with pytest.raises(ValueError, match="must not be empty"):
        service.analyse("   ")


def test_insufficient_evidence_is_an_explicit_abstention(service):
    result = service.analyse("hi")

    assert result["financial_risk"]["risk_level"] == "INSUFFICIENT_EVIDENCE"
    assert result["financial_risk"]["abstained"] is True
