"""Stable, evidence-linked protective recommendation selection."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml


class RecommendationBuilder:
    def __init__(self, catalogue_path: Path, policy_path: Path) -> None:
        catalogue = yaml.safe_load(catalogue_path.read_text(encoding="utf-8"))
        if isinstance(catalogue, dict) and "base_catalogue" in catalogue:
            base_path = catalogue_path.parent / str(catalogue["base_catalogue"])
            catalogue = yaml.safe_load(base_path.read_text(encoding="utf-8"))
        policy = yaml.safe_load(policy_path.read_text(encoding="utf-8"))
        self.texts = {
            str(key): str(value["text"])
            for key, value in catalogue["recommendations"].items()
        }
        self.policy = policy["recommendation_policy"]
        self.order = list(self.texts)

    def build(
        self,
        risk_level: str,
        url_features: dict[str, int],
        matched_indicators: list[dict[str, Any]],
        risk_assessment: dict[str, Any],
    ) -> list[dict[str, str]]:
        selected = set(str(item) for item in self.policy.get("always", []))
        if risk_level in {"MEDIUM_RISK", "HIGH_RISK"}:
            selected.update(
                str(item) for item in self.policy.get("when_elevated", [])
            )
        if url_features["url_present"]:
            selected.update(
                str(item) for item in self.policy.get("when_url_present", [])
            )
        for indicator in matched_indicators:
            selected.update(indicator["recommendations"])
        if risk_assessment["spam_support_points"]:
            selected.update(
                str(item)
                for item in self.policy.get("when_spam_and_financial_evidence", [])
            )
        if risk_level == "INSUFFICIENT_EVIDENCE":
            selected.update({"PAUSE_AND_VERIFY", "VERIFY_OFFICIAL_CHANNEL"})

        return [
            {"id": key, "text": self.texts[key]}
            for key in self.order
            if key in selected
        ]
