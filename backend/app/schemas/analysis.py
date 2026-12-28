"""Typed request and response models for analysis and model information."""

from __future__ import annotations

from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class AnalysisRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    message: str = Field(min_length=1, max_length=2000)

    @field_validator("message")
    @classmethod
    def reject_blank_message(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Message must contain non-whitespace characters.")
        return value


class SpamClassification(BaseModel):
    model_config = ConfigDict(extra="forbid")
    prediction: Literal["spam", "ham"]
    score: float
    score_type: str
    threshold: float
    calibration: str
    model_name: str
    dataset_version: str


class IndicatorEvidence(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str
    category: str
    description: str
    points: int
    source: str


class UrlAnalysis(BaseModel):
    model_config = ConfigDict(extra="forbid")
    features: dict[str, int]
    interpretation: str


class FeatureContribution(BaseModel):
    model_config = ConfigDict(extra="forbid")
    direction: Literal["spam_supporting", "ham_supporting"]
    contribution: float


class ModelExplanation(BaseModel):
    model_config = ConfigDict(extra="forbid")
    method: str
    interpretation: str
    decision_logit: float
    reconstructed_decision_logit: float
    feature_count: int
    positive_contributions: list[FeatureContribution]
    negative_contributions: list[FeatureContribution]


class FinancialRisk(BaseModel):
    model_config = ConfigDict(extra="forbid")
    policy_version: str
    risk_level: Literal[
        "LOW_OBSERVED_RISK",
        "MEDIUM_RISK",
        "HIGH_RISK",
        "INSUFFICIENT_EVIDENCE",
    ]
    risk_index: int | None
    risk_index_is_probability: Literal[False]
    summary: str
    text_indicator_points: int
    url_indicator_points: int
    spam_support_points: int
    combination_points: int
    combination_evidence: list[str]
    text_group_scores: dict[str, int]
    url_evidence: list[dict[str, Any]]
    abstained: bool


class Recommendation(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str
    text: str


class FinancialThreatCategory(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str
    name: str
    description: str
    supporting_indicator_ids: list[str]
    privacy_safe_explanation: str
    recommendation_ids: list[str]


class NoObservedFinancialThreatCategory(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str
    name: str
    description: str
    supporting_indicator_ids: list[str]
    privacy_safe_explanation: str
    recommendation_ids: list[str]


class FinancialThreatCategories(BaseModel):
    model_config = ConfigDict(extra="forbid")
    mapping_version: str
    observed_categories: list[FinancialThreatCategory]
    no_observed_category: NoObservedFinancialThreatCategory | None


class Uncertainty(BaseModel):
    model_config = ConfigDict(extra="forbid")
    model_score_is_not_fraud_probability: bool
    risk_index_is_not_fraud_probability: bool
    financial_fraud_ground_truth: str
    limitations: list[str]


class AnalysisVersions(BaseModel):
    model_config = ConfigDict(extra="forbid")
    model_sha256: str
    indicator_catalogue: str
    risk_policy: str


class AnalysisResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    request_id: str
    analysis_id: UUID | None = None
    feedback_capability: str | None = None
    persistence_status: Literal["stored", "unavailable", "disabled"]
    analysis_status: Literal["completed"]
    model_available: Literal[True]
    spam_classification: SpamClassification
    financial_risk: FinancialRisk
    financial_indicators: list[IndicatorEvidence]
    url_analysis: UrlAnalysis
    model_explanation: ModelExplanation
    recommendations: list[Recommendation]
    financial_threat_categories: FinancialThreatCategories | None = None
    processing_duration_ms: float
    component_duration_ms: dict[str, float]
    uncertainty: Uncertainty
    versions: AnalysisVersions

    def __repr_args__(self):
        return (
            item
            for item in super().__repr_args__()
            if item[0] != "feedback_capability"
        )


class ModelInfoResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    model_identifier: str
    algorithm: str
    feature_extraction: str
    classification_threshold: float
    score_type: str
    historical_evaluation: dict[str, int | float]
    intended_use: str
    known_limitations: list[str]


class RiskInfoResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    risk_engine_version: str
    supported_risk_levels: list[str]
    evidence_sources: list[str]
    scoring_explanation: str
    limitations: list[str]
