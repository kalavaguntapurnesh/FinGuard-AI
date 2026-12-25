from pathlib import Path

import numpy as np
import pytest

from ml.inference.predictor import SmsSpamPredictor

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def predictor():
    return SmsSpamPredictor.load()


def test_locked_predictor_single_and_batch_outputs_match(predictor):
    messages = [
        "A fictional transaction alert with no link.",
        "Fictional Meridian Bank: verify at https://login.example/ now.",
    ]

    assert predictor.analyse_many(messages) == [
        predictor.analyse(message) for message in messages
    ]


def test_logistic_explanation_reconstructs_decision_logit(predictor):
    explanation = predictor.explain(
        "Fictional Meridian Bank: verify at https://login.example/ immediately."
    )

    assert explanation["method"] == (
        "logistic_regression_tfidf_character_contributions"
    )
    assert np.isclose(
        explanation["decision_logit"],
        explanation["reconstructed_decision_logit"],
        atol=1e-10,
    )
    assert explanation["feature_count"] > 0


def test_explanation_uses_redacted_text_not_raw_url_or_phone(predictor):
    explanation = predictor.explain(
        "Call +1 202-555-0100 or open https://private.example/path"
    )
    rendered = str(explanation)

    assert "202-555-0100" not in rendered
    assert "private.example" not in rendered


def test_inference_masks_a_bare_host_before_using_the_locked_vectorizer(predictor):
    explanation = predictor.explain("Visit reserved.example/restore for details.")

    assert "reserved.example" not in str(explanation)


def test_loader_rejects_an_arbitrary_model_path(tmp_path):
    with pytest.raises(ValueError, match="locked local Phase 3 model"):
        SmsSpamPredictor.load(
            tmp_path / "untrusted.joblib",
            ROOT / "models" / "phase3" / "model_metadata.json",
        )


def test_loader_preserves_locked_phase3_threshold_and_checksum(predictor):
    assert predictor.model_sha256 == (
        "c4ecdb4a09a260c74819baea567d145118a639e3756c3b0de151c1f7c46fce6d"
    )
    assert predictor.metadata["selected_threshold"] == 0.5
