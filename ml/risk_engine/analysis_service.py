"""Offline analysis orchestration with no message persistence or URL access."""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any

from ml.fraud_indicators.detector import FinancialIndicatorDetector
from ml.inference.predictor import SmsSpamPredictor
from ml.preprocessing.url_features import extract_url_features
from ml.risk_engine.recommendations import RecommendationBuilder
from ml.risk_engine.risk_engine import FinancialRiskEngine
from ml.risk_engine.threat_categories import FinancialThreatCategoriser


class ModelUnavailableError(RuntimeError):
    """Raised rather than returning a fabricated or stale prediction."""


class AnalysisService:
    def __init__(
        self,
        predictor: SmsSpamPredictor | None,
        project_root: Path,
        catalogue_path: Path | None = None,
        risk_path: Path | None = None,
    ) -> None:
        if predictor is None:
            raise ModelUnavailableError("The locked SMS model is unavailable.")
        self.predictor = predictor
        catalogue_path = catalogue_path or project_root / "configs" / "financial_indicators.yaml"
        risk_path = risk_path or project_root / "configs" / "phase4_risk.yaml"
        self.indicators = FinancialIndicatorDetector(catalogue_path)
        self.risk_engine = FinancialRiskEngine(risk_path)
        self.recommendations = RecommendationBuilder(catalogue_path, risk_path)
        category_path = project_root / "configs" / "financial_threat_categories.yaml"
        self.threat_categories = FinancialThreatCategoriser(category_path)

    def analyse(self, message: str) -> dict[str, Any]:
        started = time.perf_counter()
        spam = self.predictor.analyse(message)
        predictor_ms = (time.perf_counter() - started) * 1000
        url_started = time.perf_counter()
        url_features = extract_url_features(message)
        url_ms = (time.perf_counter() - url_started) * 1000
        rules_started = time.perf_counter()
        matched = self.indicators.detect(message, url_features)
        rules_ms = (time.perf_counter() - rules_started) * 1000
        risk = self.risk_engine.assess(message, spam, url_features, matched)
        explanation_started = time.perf_counter()
        model_explanation = self.predictor.explain(message)
        explanation_ms = (time.perf_counter() - explanation_started) * 1000
        recommendations = self.recommendations.build(
            risk["risk_level"], url_features, matched, risk
        )
        category_started = time.perf_counter()
        threat_categories = self.threat_categories.categorise(
            matched,
            recommendations,
            risk["risk_level"],
        )
        category_ms = (time.perf_counter() - category_started) * 1000
        duration_ms = (time.perf_counter() - started) * 1000
        return {
            "schema_version": "phase4-analysis-v1",
            "analysis_status": "completed",
            "model_available": True,
            "spam_classification": {
                "prediction": spam["prediction"],
                "score": spam["score"],
                "score_type": spam["score_type"],
                "threshold": spam["threshold"],
                "calibration": spam["calibration"],
                "model_name": spam["model_name"],
                "dataset_version": spam["dataset_version"],
            },
            "financial_risk": risk,
            "financial_indicators": [
                {
                    "id": item["id"],
                    "category": item["category"],
                    "description": item["description"],
                    "points": item["points"],
                    "source": item["source"],
                }
                for item in matched
            ],
            "url_analysis": {
                "features": url_features,
                "interpretation": "Structural URL indicators are static clues and do not establish maliciousness.",
            },
            "model_explanation": model_explanation,
            "recommendations": recommendations,
            "financial_threat_categories": threat_categories,
            "processing_duration_ms": duration_ms,
            "component_duration_ms": {
                "model_prediction_ms": predictor_ms,
                "financial_rule_ms": rules_ms,
                "static_url_ms": url_ms,
                "model_explanation_ms": explanation_ms,
                "category_mapping_ms": category_ms,
            },
            "uncertainty": {
                "model_score_is_not_fraud_probability": True,
                "risk_index_is_not_fraud_probability": True,
                "financial_fraud_ground_truth": "unverified",
                "limitations": [
                    "The result is decision support, not a guarantee of legitimacy or fraud.",
                    "The historical score measures SMS spam; it is not calibrated for fraud.",
                    "Static URL indicators do not establish maliciousness.",
                ],
            },
            "versions": {
                "model_sha256": self.predictor.model_sha256,
                "indicator_catalogue": self.indicators.version,
                "risk_policy": self.risk_engine.version,
            },
        }
