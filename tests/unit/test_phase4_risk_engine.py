from pathlib import Path

from ml.fraud_indicators.detector import FinancialIndicatorDetector
from ml.preprocessing.url_features import extract_url_features
from ml.risk_engine.risk_engine import FinancialRiskEngine

ROOT = Path(__file__).resolve().parents[2]


def _engines():
    catalogue_path = ROOT / "configs" / "financial_indicators.yaml"
    risk_path = ROOT / "configs" / "phase4_risk.yaml"
    return FinancialIndicatorDetector(catalogue_path), FinancialRiskEngine(risk_path)


def _assess(message, prediction="ham"):
    detector, engine = _engines()
    url_features = extract_url_features(message)
    indicators = detector.detect(message, url_features)
    result = engine.assess(
        message,
        {"prediction": prediction},
        url_features,
        indicators,
    )
    return indicators, result


def test_bank_name_alone_does_not_establish_financial_risk():
    indicators, result = _assess("Fictional Meridian Bank")

    assert not any(item["points"] for item in indicators)
    assert result["risk_level"] == "LOW_OBSERVED_RISK"
    assert result["risk_index"] == 0


def test_bank_sender_label_is_context_only_not_fraud_evidence():
    indicators, result = _assess("Fictional Meridian Bank: account notice")

    assert "INSTITUTION_CLAIM" in {item["id"] for item in indicators}
    assert result["risk_index"] == 0


def test_denial_of_secret_sharing_is_not_counted_as_a_secret_request():
    indicators, result = _assess(
        "Never share your PIN or password; check your account in the official app."
    )

    assert "CREDENTIAL_REQUEST" not in {item["id"] for item in indicators}
    assert result["text_indicator_points"] == 0


def test_explicit_secret_request_and_pressure_raise_caution():
    indicators, result = _assess(
        "Reply with your PIN now to unlock your card."
    )

    assert {"CREDENTIAL_REQUEST", "URGENCY_PRESSURE"} <= {
        item["id"] for item in indicators
    }
    assert result["risk_level"] == "HIGH_RISK"
    assert result["risk_index_is_probability"] is False


def test_spam_prediction_alone_cannot_raise_financial_risk():
    _, result = _assess(
        "A routine message with enough ordinary content for review.",
        prediction="spam",
    )

    assert result["spam_support_points"] == 0
    assert result["risk_level"] == "LOW_OBSERVED_RISK"


def test_url_presence_alone_is_not_scored_as_malicious():
    _, result = _assess(
        "For reference, visit https://service.example/information.",
    )

    assert result["url_indicator_points"] == 0
    assert result["risk_level"] == "LOW_OBSERVED_RISK"


def test_legitimate_otp_warning_is_not_a_secret_request():
    indicators, result = _assess(
        "Fictional Meridian Bank: we sent a one-time code. "
        "Never share this code."
    )

    assert "CREDENTIAL_REQUEST" not in {item["id"] for item in indicators}
    assert "LEGITIMATE_OTP_WARNING" in {item["id"] for item in indicators}
    assert result["risk_level"] == "LOW_OBSERVED_RISK"


def test_legitimate_transaction_notice_is_not_payment_request():
    indicators, result = _assess(
        "Fictional Meridian Bank: a purchase of GBP 12.34 was approved "
        "and is available in the official app."
    )

    assert "PAYMENT_REQUEST" not in {item["id"] for item in indicators}
    assert result["risk_level"] == "LOW_OBSERVED_RISK"


def test_short_context_poor_message_is_insufficient():
    _, result = _assess("Account update")

    assert result["risk_level"] == "INSUFFICIENT_EVIDENCE"
    assert result["abstained"] is True


def test_phase7_2_candidate_detects_imperative_pin_request_after_warning():
    candidate_catalogue = ROOT / "configs" / "financial_indicators_phase7_2_candidate.yaml"
    candidate_risk = ROOT / "configs" / "phase7_2_refined_risk_v1.yaml"
    detector = FinancialIndicatorDetector(candidate_catalogue)
    engine = FinancialRiskEngine(candidate_risk)
    message = "Example Bank will never ask for your PIN. Send it here to reverse a charge."
    url_features = extract_url_features(message)
    indicators = detector.detect(message, url_features)
    result = engine.assess(
        message,
        {"prediction": "ham"},
        url_features,
        indicators,
    )

    assert "CREDENTIAL_REQUEST" in {item["id"] for item in indicators}
    assert result["risk_level"] == "HIGH_RISK"


def test_phase7_2_candidate_preserves_legitimate_financial_notification():
    candidate_catalogue = ROOT / "configs" / "financial_indicators_phase7_2_candidate.yaml"
    candidate_risk = ROOT / "configs" / "phase7_2_refined_risk_v1.yaml"
    detector = FinancialIndicatorDetector(candidate_catalogue)
    engine = FinancialRiskEngine(candidate_risk)
    message = "Fictional Northstar Bank approved a purchase of GBP 12.34."
    url_features = extract_url_features(message)
    indicators = detector.detect(message, url_features)
    result = engine.assess(
        message,
        {"prediction": "ham"},
        url_features,
        indicators,
    )

    assert result["risk_level"] == "LOW_OBSERVED_RISK"


def test_phase7_2_candidate_keeps_context_poor_url_ambiguous():
    candidate_catalogue = ROOT / "configs" / "financial_indicators_phase7_2_candidate.yaml"
    candidate_risk = ROOT / "configs" / "phase7_2_refined_risk_v1.yaml"
    detector = FinancialIndicatorDetector(candidate_catalogue)
    engine = FinancialRiskEngine(candidate_risk)
    message = "Fictional Northstar Bank: https://reserved.example/status"
    url_features = extract_url_features(message)
    indicators = detector.detect(message, url_features)
    result = engine.assess(
        message,
        {"prediction": "ham"},
        url_features,
        indicators,
    )

    assert result["risk_level"] == "INSUFFICIENT_EVIDENCE"
    assert result["abstained"] is True
