"""Public analysis, model information, and risk information endpoints."""

from __future__ import annotations

import logging
import threading
import time
from sqlalchemy.exc import SQLAlchemyError
from typing import Any

from fastapi import APIRouter, Request

from backend.app.core.exceptions import ApiError
from backend.app.schemas.analysis import (
    AnalysisRequest,
    AnalysisResponse,
    FeatureContribution,
    ModelExplanation,
    ModelInfoResponse,
    RiskInfoResponse,
)
from backend.app.schemas.errors import ErrorResponse
from backend.app.services.analysis_persistence_service import (
    create_feedback_capability,
    persist_analysis,
)

router = APIRouter(tags=["analysis"])
LOGGER = logging.getLogger("finguard")
HISTORICAL_TEST_SUMMARY = {
    "records": 767,
    "tn": 674,
    "fp": 1,
    "fn": 8,
    "tp": 84,
    "accuracy": 0.9883,
    "spam_precision": 0.9882,
    "spam_recall": 0.9130,
    "spam_f1": 0.9492,
    "false_positive_rate": 0.0015,
    "roc_auc": 0.9932,
    "average_precision": 0.9795,
}


def _public_explanation(raw: dict[str, Any]) -> ModelExplanation:
    positive = [
        FeatureContribution(
            direction="spam_supporting",
            contribution=float(item["contribution"]),
        )
        for item in raw["positive_contributions"]
    ]
    negative = [
        FeatureContribution(
            direction="ham_supporting",
            contribution=float(item["contribution"]),
        )
        for item in raw["negative_contributions"]
    ]
    return ModelExplanation(
        method=raw["method"],
        interpretation=(
            "Coefficient contributions explain historical SMS-spam log-odds. "
            "Character fragments are omitted to avoid exposing private vocabulary."
        ),
        decision_logit=raw["decision_logit"],
        reconstructed_decision_logit=raw["reconstructed_decision_logit"],
        feature_count=raw["feature_count"],
        positive_contributions=positive,
        negative_contributions=negative,
    )


@router.post(
    "/analyse",
    response_model=AnalysisResponse,
    responses={
        400: {"model": ErrorResponse, "description": "Malformed request"},
        413: {"model": ErrorResponse, "description": "Request body too large"},
        415: {"model": ErrorResponse, "description": "Unsupported content type"},
        422: {"model": ErrorResponse, "description": "Invalid analysis request"},
        500: {"model": ErrorResponse, "description": "Unexpected analysis failure"},
        503: {
            "model": ErrorResponse,
            "description": "Analysis or required persistence unavailable",
        },
    },
)
def analyse(payload: AnalysisRequest, request: Request) -> AnalysisResponse:
    settings = request.app.state.settings
    if len(payload.message) > settings.max_sms_length:
        raise ApiError(
            422,
            "MESSAGE_TOO_LONG",
            "Message exceeds the configured maximum length.",
        )
    service = getattr(request.app.state, "analysis_service", None)
    if service is None:
        raise ApiError(
            503,
            "ANALYSIS_UNAVAILABLE",
            "Required analysis components are unavailable.",
        )
    semaphore: threading.BoundedSemaphore = request.app.state.analysis_semaphore
    if not semaphore.acquire(blocking=False):
        raise ApiError(
            503,
            "ANALYSIS_CAPACITY_EXCEEDED",
            "The analysis service is busy; retry later.",
        )
    try:
        started = time.perf_counter()
        result = service.analyse(payload.message)
        elapsed_seconds = time.perf_counter() - started
        if elapsed_seconds > settings.request_timeout_seconds:
            LOGGER.warning(
                "analysis_budget_exceeded",
                extra={
                    "event": "analysis_budget_exceeded",
                    "request_id": request.state.request_id,
                },
            )
            raise ApiError(
                503,
                "ANALYSIS_TIMEOUT",
                "Analysis exceeded the configured time budget; retry later.",
            )
    except ApiError:
        raise
    except Exception as exc:
        LOGGER.error(
            "analysis_failed",
            extra={
                "event": "analysis_failed",
                "request_id": request.state.request_id,
                "category": type(exc).__name__,
            },
        )
        raise ApiError(
            500,
            "ANALYSIS_FAILED",
            "The analysis could not be completed.",
        ) from exc
    finally:
        semaphore.release()

    analysis_id = None
    feedback_capability = None
    persistence_status = "disabled"
    if settings.database_enabled:
        runtime = getattr(request.app.state, "database_runtime", None)
        persistence_status = "unavailable"
        if runtime is not None:
            token, token_digest, token_expires_at = create_feedback_capability()
            try:
                with runtime.session_factory.begin() as session:
                    persisted_analysis_id = persist_analysis(
                        session,
                        service=service,
                        request_identifier=request.state.request_id,
                        result=result,
                        capability_digest=token_digest,
                        capability_expires_at=token_expires_at,
                    )
                analysis_id = persisted_analysis_id
                feedback_capability = token
                persistence_status = "stored"
            except SQLAlchemyError as exc:
                LOGGER.error(
                    "analysis_persistence_failed",
                    extra={
                        "event": "analysis_persistence_failed",
                        "request_id": request.state.request_id,
                        "category": type(exc).__name__,
                    },
                )
        if persistence_status != "stored":
            if settings.analysis_persistence_policy == "required":
                raise ApiError(
                    503,
                    "ANALYSIS_PERSISTENCE_UNAVAILABLE",
                    "Analysis persistence is unavailable.",
                )

    risk = result["financial_risk"]
    explanation = _public_explanation(result["model_explanation"])
    spam = result["spam_classification"]
    return AnalysisResponse(
        request_id=request.state.request_id,
        analysis_id=analysis_id,
        feedback_capability=feedback_capability,
        persistence_status=persistence_status,
        analysis_status=result["analysis_status"],
        model_available=result["model_available"],
        spam_classification=spam,
        financial_risk=risk,
        financial_indicators=result["financial_indicators"],
        url_analysis=result["url_analysis"],
        model_explanation=explanation,
        recommendations=result["recommendations"],
        financial_threat_categories=result.get("financial_threat_categories"),
        processing_duration_ms=result["processing_duration_ms"],
        component_duration_ms=result["component_duration_ms"],
        uncertainty=result["uncertainty"],
        versions=result["versions"],
    )


@router.get(
    "/model/info",
    response_model=ModelInfoResponse,
    responses={503: {"model": ErrorResponse, "description": "Model unavailable"}},
)
def model_info(request: Request) -> ModelInfoResponse:
    service = getattr(request.app.state, "analysis_service", None)
    if service is None:
        raise ApiError(503, "MODEL_UNAVAILABLE", "The model is unavailable.")
    metadata = service.model_metadata
    return ModelInfoResponse(
        model_identifier=metadata["model_name"],
        algorithm="Logistic Regression",
        feature_extraction="Character-level TF-IDF (3-5 character n-grams)",
        classification_threshold=float(metadata["selected_threshold"]),
        score_type=metadata["score_type"],
        historical_evaluation=HISTORICAL_TEST_SUMMARY,
        intended_use=(
            "Historical SMS spam classification as one evidence source in a "
            "defensive decision-support prototype."
        ),
        known_limitations=[
            "Historical SMS spam estimates are not financial-fraud probabilities.",
            "The model has not been validated as a financial-fraud classifier.",
            "Historical dataset performance does not establish contemporary performance.",
            "Feature coefficients are not causal explanations.",
        ],
    )


@router.get(
    "/risk/info",
    response_model=RiskInfoResponse,
    responses={503: {"model": ErrorResponse, "description": "Risk engine unavailable"}},
)
def risk_info(request: Request) -> RiskInfoResponse:
    service = getattr(request.app.state, "analysis_service", None)
    if service is None:
        raise ApiError(503, "RISK_ENGINE_UNAVAILABLE", "The risk engine is unavailable.")
    return RiskInfoResponse(
        risk_engine_version=service.risk_engine_version,
        supported_risk_levels=[
            "LOW_OBSERVED_RISK",
            "MEDIUM_RISK",
            "HIGH_RISK",
            "INSUFFICIENT_EVIDENCE",
        ],
        evidence_sources=[
            "Uncalibrated historical SMS spam score",
            "Configuration-driven financial text indicators",
            "Offline static URL structure",
        ],
        scoring_explanation=(
            "A deterministic, configuration-driven heuristic combines deduplicated "
            "indicator groups. The risk index is not a statistical probability."
        ),
        limitations=[
            "Financial-fraud ground truth is not verified.",
            "A low observed risk does not guarantee a message is safe.",
            "URL structure does not establish maliciousness or sender identity.",
        ],
    )
