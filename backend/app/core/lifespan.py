"""Application lifespan and one-time loading of trusted local components."""

from __future__ import annotations

import hashlib
import logging
from contextlib import asynccontextmanager
from pathlib import Path
from typing import AsyncIterator, Callable

import yaml
from fastapi import FastAPI

from backend.app.core.artifact_integrity import (
    MODEL_SHA256,
    PHASE7_2_INDICATOR_CONFIG_SHA256,
    PHASE7_2_RISK_CONFIG_SHA256,
    PHASE7_3_CATEGORY_MAPPING_SHA256,
    RISK_CONFIG_SHA256,
)
from backend.app.core.config import PROJECT_ROOT, Settings
from backend.app.core.database import DatabaseRuntime
from backend.app.services.analysis_service import BackendAnalysisService


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_analysis_service(settings: Settings) -> BackendAnalysisService:
    configured_paths = {
        "model": (
            settings.model_artifact_path,
            Path("models/phase3/selected_pipeline.joblib"),
        ),
        "metadata": (
            settings.model_metadata_path,
            Path("models/phase3/model_metadata.json"),
        ),
        "lock": (
            settings.model_lock_path,
            Path("models/phase3/locked_experiment.json"),
        ),
    }
    resolved_paths = {}
    for name, (configured, trusted_relative) in configured_paths.items():
        resolved = settings.resolve_project_path(configured)
        if resolved != (PROJECT_ROOT / trusted_relative).resolve():
            raise ValueError(f"Configured {name} path is not the trusted local artifact.")
        resolved_paths[name] = resolved

    trusted_risk_configs = {
        (PROJECT_ROOT / "configs/phase4_risk.yaml").resolve(): (
            RISK_CONFIG_SHA256,
            "phase4-refined-risk-v1",
        ),
        (PROJECT_ROOT / "configs/phase7_2_refined_risk_v1.yaml").resolve(): (
            PHASE7_2_RISK_CONFIG_SHA256,
            "phase7_2-refined-risk-v1",
        ),
    }
    trusted_indicator_configs = {
        (PROJECT_ROOT / "configs/financial_indicators.yaml").resolve(): (
            "f5abcc0c8d9c32f4954e955a20fd425b524ca8c3f446e227db2414a58a789b6d",
            "financial-indicators-v1",
        ),
        (
            PROJECT_ROOT
            / "configs/financial_indicators_phase7_2_candidate.yaml"
        ).resolve(): (
            PHASE7_2_INDICATOR_CONFIG_SHA256,
            "financial-indicators-phase7_2-candidate-v1",
        ),
    }
    risk_path = settings.resolve_project_path(settings.risk_config_path)
    indicator_path = settings.resolve_project_path(settings.indicator_config_path)
    risk_artifact = trusted_risk_configs.get(risk_path)
    if risk_artifact is None:
        raise ValueError("Configured risk configuration path is not a trusted local artifact.")
    indicator_artifact = trusted_indicator_configs.get(indicator_path)
    if indicator_artifact is None:
        raise ValueError(
            "Configured indicator configuration path is not a trusted local artifact."
        )

    model_path = resolved_paths["model"]
    metadata_path = resolved_paths["metadata"]
    lock_path = resolved_paths["lock"]
    if _sha256(model_path) != MODEL_SHA256:
        raise ValueError("Locked model checksum validation failed.")
    if _sha256(risk_path) != risk_artifact[0]:
        raise ValueError("Frozen risk configuration checksum validation failed.")
    if _sha256(indicator_path) != indicator_artifact[0]:
        raise ValueError("Frozen indicator configuration checksum validation failed.")

    risk_config = yaml.safe_load(risk_path.read_text(encoding="utf-8"))
    if risk_config.get("policy_version") != risk_artifact[1]:
        raise ValueError("Frozen risk configuration version is unsupported.")

    category_path = PROJECT_ROOT / "configs" / "financial_threat_categories.yaml"
    if _sha256(category_path) != PHASE7_3_CATEGORY_MAPPING_SHA256:
        raise ValueError("Frozen threat category mapping checksum validation failed.")

    from ml.inference.predictor import SmsSpamPredictor
    from ml.risk_engine.analysis_service import AnalysisService

    predictor = SmsSpamPredictor.load(model_path, metadata_path)
    if predictor.model_sha256 != MODEL_SHA256:
        raise ValueError("Loaded model checksum differs from the approved model.")
    domain_service = AnalysisService(
        predictor,
        PROJECT_ROOT,
        catalogue_path=indicator_path,
        risk_path=risk_path,
    )
    if domain_service.risk_engine.version != risk_artifact[1]:
        raise ValueError("Risk engine version does not match the selected configuration.")
    if domain_service.indicators.version != indicator_artifact[1]:
        raise ValueError("Financial indicator catalogue version is unsupported.")
    if domain_service.threat_categories.version != "financial-threat-categories-v1":
        raise ValueError("Frozen threat category mapping version is unsupported.")
    if not lock_path.is_file() or not indicator_path.is_file():
        raise FileNotFoundError("A required local model or indicator artifact is missing.")
    return BackendAnalysisService(domain_service, risk_artifact[0])


def create_lifespan(
    settings: Settings,
    logger: logging.Logger,
    loader: Callable[[Settings], BackendAnalysisService] = load_analysis_service,
):
    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        app.state.analysis_service = None
        app.state.model_ready = False
        app.state.risk_engine_ready = False
        app.state.database_runtime = None
        app.state.database_schema_ready = False
        try:
            service = loader(settings)
            app.state.analysis_service = service
            app.state.model_ready = True
            app.state.risk_engine_ready = True
            logger.info("runtime_ready", extra={"event": "runtime_ready"})
        except Exception as exc:
            app.state.startup_failure_category = type(exc).__name__
            logger.error(
                "runtime_unavailable",
                extra={
                    "event": "runtime_unavailable",
                    "category": type(exc).__name__,
                },
            )
        if settings.database_enabled:
            try:
                runtime = DatabaseRuntime(settings)
                app.state.database_runtime = runtime
                if (
                    app.state.analysis_service is not None
                    and runtime.check_connectivity()
                ):
                    app.state.database_schema_ready = (
                        runtime.ensure_model_version_registered(
                            app.state.analysis_service
                        )
                    )
                if not app.state.database_schema_ready:
                    logger.warning(
                        "database_persistence_unavailable",
                        extra={
                            "event": "database_persistence_unavailable",
                            "category": "DatabaseNotReady",
                        },
                    )
            except Exception as exc:
                app.state.database_failure_category = type(exc).__name__
                logger.error(
                    "database_initialization_failed",
                    extra={
                        "event": "database_initialization_failed",
                        "category": type(exc).__name__,
                    },
                )
        try:
            yield
        finally:
            if app.state.database_runtime is not None:
                app.state.database_runtime.dispose()
            app.state.analysis_service = None
            app.state.model_ready = False
            app.state.risk_engine_ready = False
            app.state.database_runtime = None

    return lifespan
