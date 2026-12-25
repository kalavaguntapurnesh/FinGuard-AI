"""Load and explain the locked Phase 3 SMS classifier."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import joblib

from ml.preprocessing.text_normalization import redact_sensitive_text
from ml.preprocessing.url_features import URL_PATTERN as STATIC_URL_PATTERN


class SmsSpamPredictor:
    def __init__(self, pipeline: Any, metadata: dict[str, Any]) -> None:
        self._validate_pipeline(pipeline, metadata)
        self._pipeline = pipeline
        self._metadata = metadata
        vectorizer = pipeline.named_steps.get("features")
        classifier = pipeline.named_steps.get("classifier")
        self._feature_names = (
            vectorizer.get_feature_names_out()
            if hasattr(vectorizer, "get_feature_names_out")
            else None
        )
        self._coefficients = (
            classifier.coef_[0]
            if hasattr(classifier, "coef_")
            else None
        )
        self._intercept = (
            float(classifier.intercept_[0])
            if hasattr(classifier, "intercept_")
            else None
        )

    @classmethod
    def load(
        cls,
        model_path: Path | None = None,
        metadata_path: Path | None = None,
    ) -> "SmsSpamPredictor":
        project_root = Path(__file__).resolve().parents[2]
        trusted_model = project_root / "models" / "phase3" / "selected_pipeline.joblib"
        trusted_metadata = project_root / "models" / "phase3" / "model_metadata.json"
        trusted_lock = project_root / "models" / "phase3" / "locked_experiment.json"
        selected_model = trusted_model if model_path is None else Path(model_path)
        selected_metadata = (
            trusted_metadata if metadata_path is None else Path(metadata_path)
        )
        if selected_model.resolve() != trusted_model.resolve():
            raise ValueError("Only the locked local Phase 3 model artifact may be loaded.")
        if selected_metadata.resolve() != trusted_metadata.resolve():
            raise ValueError("Only the locked local Phase 3 metadata may be loaded.")

        metadata = json.loads(selected_metadata.read_text(encoding="utf-8"))
        lock = json.loads(trusted_lock.read_text(encoding="utf-8"))
        expected_sha256 = lock["pipeline_sha256"]
        actual_sha256 = hashlib.sha256(selected_model.read_bytes()).hexdigest()
        if (
            actual_sha256 != expected_sha256
            or metadata.get("pipeline_sha256") != expected_sha256
        ):
            raise ValueError("The model artifact checksum does not match its metadata.")
        return cls(joblib.load(selected_model), metadata)

    def analyse(self, message: str) -> dict[str, Any]:
        return self.analyse_many([message])[0]

    def analyse_many(self, messages: list[str]) -> list[dict[str, Any]]:
        if not messages:
            return []
        redacted = [self._validate_message(message) for message in messages]
        probabilities = self._pipeline.predict_proba(redacted)
        classifier = self._pipeline.named_steps["classifier"]
        if hasattr(classifier, "classes_"):
            classes = list(classifier.classes_)
            spam_index = classes.index(
                self._metadata.get("label_mapping", {"spam": 1})["spam"]
            )
        elif "pipeline_sha256" in self._metadata:
            raise ValueError("The model class mapping is unavailable.")
        else:
            spam_index = 1
        threshold = float(self._metadata["selected_threshold"])
        return [
            {
                "prediction": "spam" if score >= threshold else "ham",
                "score": score,
                "score_type": self._metadata["score_type"],
                "threshold": threshold,
                "model_name": self._metadata["model_name"],
                "dataset_version": self._metadata["dataset_version"],
                "calibration": self._metadata["calibration"],
            }
            for score in (float(row[spam_index]) for row in probabilities)
        ]

    def explain(self, message: str, limit: int = 8) -> dict[str, Any]:
        if limit < 1 or limit > 50:
            raise ValueError("Explanation limit must be between 1 and 50.")
        redacted = self._validate_message(message)
        vectorizer = self._pipeline.named_steps["features"]
        classifier = self._pipeline.named_steps["classifier"]
        features = vectorizer.transform([redacted])
        coefficients = self._coefficients
        if coefficients is None:
            raise ValueError("The locked model does not expose linear coefficients.")
        contributions = features.multiply(coefficients).tocsr()
        feature_names = self._feature_names
        if feature_names is None:
            raise ValueError("The locked model does not expose feature names.")
        pairs = [
            (int(index), float(value))
            for index, value in zip(contributions.indices, contributions.data)
            if value != 0
        ]
        positive = sorted(
            (item for item in pairs if item[1] > 0),
            key=lambda item: item[1],
            reverse=True,
        )[:limit]
        negative = sorted(
            (item for item in pairs if item[1] < 0), key=lambda item: item[1]
        )[:limit]
        intercept = (
            self._intercept
            if self._intercept is not None
            else float(classifier.intercept_[0])
        )
        reconstructed = intercept + sum(value for _, value in pairs)
        decision_score = float(classifier.decision_function(features)[0])
        return {
            "method": "logistic_regression_tfidf_character_contributions",
            "interpretation": "Contributions explain the SMS spam logit, not financial risk.",
            "intercept": intercept,
            "decision_logit": decision_score,
            "reconstructed_decision_logit": reconstructed,
            "feature_count": len(pairs),
            "positive_contributions": [
                {"feature": str(feature_names[index]), "contribution": value}
                for index, value in positive
            ],
            "negative_contributions": [
                {"feature": str(feature_names[index]), "contribution": value}
                for index, value in negative
            ],
        }

    @staticmethod
    def _validate_message(message: str) -> str:
        if not isinstance(message, str):
            raise TypeError("Message must be a string.")
        if not message.strip():
            raise ValueError("Message must not be empty.")
        if len(message) > 10_000:
            raise ValueError("Message exceeds the 10,000-character analysis limit.")
        redacted = redact_sensitive_text(message)
        return STATIC_URL_PATTERN.sub("<URL>", redacted)

    @staticmethod
    def _validate_pipeline(pipeline: Any, metadata: dict[str, Any]) -> None:
        try:
            steps = set(pipeline.named_steps)
        except (AttributeError, KeyError, TypeError) as exc:
            raise ValueError("The Phase 3 pipeline structure is invalid.") from exc
        if "label_mapping" in metadata or "pipeline_sha256" in metadata:
            if steps != {"features", "classifier"}:
                raise ValueError(
                    "The Phase 3 pipeline steps are not supported."
                )
        classifier = pipeline.named_steps["classifier"]
        if hasattr(classifier, "classes_"):
            if list(classifier.classes_) != [0, 1]:
                raise ValueError("The Phase 3 pipeline classes are not supported.")
        if "label_mapping" in metadata and metadata["label_mapping"] != {
            "ham": 0,
            "spam": 1,
        }:
            raise ValueError("The model label mapping is not supported.")
        if metadata.get("score_type") != "uncalibrated_probability":
            raise ValueError("The locked model score type is not supported.")
        if not 0.0 <= float(metadata.get("selected_threshold", -1)) <= 1.0:
            raise ValueError("The model threshold is outside the valid range.")

    @property
    def model_sha256(self) -> str:
        return str(self._metadata["pipeline_sha256"])

    @property
    def metadata(self) -> dict[str, Any]:
        return dict(self._metadata)
