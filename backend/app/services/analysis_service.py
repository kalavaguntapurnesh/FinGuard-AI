"""Thin adapter over the existing Phase 4 domain analysis service."""

from __future__ import annotations

from typing import Any


class BackendAnalysisService:
    def __init__(self, domain_service: Any) -> None:
        self._domain_service = domain_service

    def analyse(self, message: str) -> dict[str, Any]:
        return self._domain_service.analyse(message)

    @property
    def model_metadata(self) -> dict[str, Any]:
        return self._domain_service.predictor.metadata

    @property
    def risk_engine_version(self) -> str:
        return self._domain_service.risk_engine.version

    @property
    def indicator_catalogue_version(self) -> str:
        return self._domain_service.indicators.version
