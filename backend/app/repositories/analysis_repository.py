"""Persistence functions for analysis metadata and model provenance."""

from __future__ import annotations

from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.models.analysis import AnalysisRecord
from backend.app.models.model_version import ModelVersion


def ensure_model_version(
    session: Session,
    metadata: dict,
    risk_version: str,
    model_sha256: str,
    risk_config_sha256: str,
) -> ModelVersion:
    query = select(ModelVersion).where(
        ModelVersion.artifact_sha256 == model_sha256,
        ModelVersion.risk_configuration_sha256 == risk_config_sha256,
    )
    model_version = session.scalar(query)
    if model_version is None:
        model_version = ModelVersion(
            model_version_id=uuid4(),
            model_identifier=metadata["model_name"],
            algorithm="Logistic Regression",
            artifact_sha256=model_sha256,
            risk_configuration_version=risk_version,
            risk_configuration_sha256=risk_config_sha256,
            classification_threshold=float(metadata["selected_threshold"]),
            score_type=metadata["score_type"],
        )
        session.add(model_version)
        session.flush()
    return model_version


def create_analysis_record(
    session: Session,
    *,
    request_identifier: str,
    result: dict,
    model_version_id: UUID,
    capability_digest: str,
    capability_expires_at,
) -> AnalysisRecord:
    spam = result["spam_classification"]
    risk = result["financial_risk"]
    record = AnalysisRecord(
        analysis_id=uuid4(),
        request_identifier=request_identifier,
        analysis_status=result["analysis_status"],
        risk_level=risk["risk_level"],
        risk_index=risk["risk_index"],
        spam_prediction=spam["prediction"],
        spam_score=float(spam["score"]),
        spam_score_type=spam["score_type"],
        model_version_id=model_version_id,
        risk_configuration_version=result["versions"]["risk_policy"],
        processing_duration_ms=float(result["processing_duration_ms"]),
        financial_indicator_ids=[
            str(item["id"]) for item in result["financial_indicators"]
        ],
        threat_category_ids=[
            str(item["id"])
            for item in (
                result.get("financial_threat_categories", {})
                .get("observed_categories", [])
            )
        ],
        threat_category_mapping_version=(
            result.get("financial_threat_categories", {}).get("mapping_version")
        ),
        feedback_capability_digest=capability_digest,
        feedback_capability_expires_at=capability_expires_at,
    )
    session.add(record)
    session.flush()
    return record
