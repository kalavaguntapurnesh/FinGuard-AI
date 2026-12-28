"""Presentation-only categorisation of existing financial indicator evidence."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml


class FinancialThreatCategoriser:
    def __init__(self, mapping_path: Path) -> None:
        mapping = yaml.safe_load(mapping_path.read_text(encoding="utf-8"))
        if not isinstance(mapping, dict) or not isinstance(mapping.get("categories"), list):
            raise ValueError("Financial threat category mapping is malformed.")
        self.version = str(mapping["mapping_version"])
        self.categories: list[dict[str, Any]] = []
        seen_ids: set[str] = set()
        for category in mapping["categories"]:
            category_id = str(category["id"])
            if category_id in seen_ids:
                raise ValueError(f"Duplicate financial threat category id: {category_id}")
            seen_ids.add(category_id)
            self.categories.append(
                {
                    "id": category_id,
                    "name": str(category["name"]),
                    "description": str(category["description"]),
                    "indicator_ids": {
                        str(item) for item in category.get("indicator_ids", [])
                    },
                    "privacy_safe_explanation": str(
                        category["privacy_safe_explanation"]
                    ),
                    "recommendation_ids": [
                        str(item) for item in category.get("recommendation_ids", [])
                    ],
                }
            )
        self.no_category = mapping["no_observed_category"]

    def categorise(
        self,
        matched_indicators: list[dict[str, Any]],
        recommendations: list[dict[str, str]],
        risk_level: str | None = None,
    ) -> dict[str, Any]:
        if risk_level in {
            "LOW_OBSERVED_RISK",
            "INSUFFICIENT_EVIDENCE",
        }:
            return {
                "mapping_version": self.version,
                "observed_categories": [],
                "no_observed_category": {
                    "id": str(self.no_category["id"]),
                    "name": str(self.no_category["name"]),
                    "description": str(self.no_category["description"]),
                    "supporting_indicator_ids": [],
                    "privacy_safe_explanation": str(
                        self.no_category["privacy_safe_explanation"]
                    ),
                    "recommendation_ids": [],
                },
            }
        matched_ids = {
            str(item["id"])
            for item in matched_indicators
            if isinstance(item, dict) and "id" in item
        }
        if "LEGITIMATE_OTP_WARNING" in matched_ids:
            matched_ids.discard("CREDENTIAL_REQUEST")
            matched_ids.discard("FINANCIAL_DATA_REQUEST")
        if "LEGITIMATE_TRANSACTION_NOTICE" in matched_ids:
            matched_ids.discard("TRANSACTION_NOTICE")
            matched_ids.discard("SMS_APPROVAL_REQUEST")
            matched_ids.discard("REPLY_REQUEST")
        returned: list[dict[str, Any]] = []
        recommendation_ids = {
            str(item["id"])
            for item in recommendations
            if isinstance(item, dict) and "id" in item
        }
        for category in self.categories:
            supporting = sorted(
                matched_ids & category["indicator_ids"]
            )
            if not supporting:
                continue
            relevant_recommendations = [
                recommendation_id
                for recommendation_id in category["recommendation_ids"]
                if recommendation_id in recommendation_ids
            ]
            returned.append(
                {
                    "id": category["id"],
                    "name": category["name"],
                    "description": category["description"],
                    "supporting_indicator_ids": supporting,
                    "privacy_safe_explanation": category[
                        "privacy_safe_explanation"
                    ],
                    "recommendation_ids": relevant_recommendations,
                }
            )
        returned.sort(key=lambda item: item["id"])
        no_observed = (
            {
                "id": str(self.no_category["id"]),
                "name": str(self.no_category["name"]),
                "description": str(self.no_category["description"]),
                "supporting_indicator_ids": [],
                "privacy_safe_explanation": str(
                    self.no_category["privacy_safe_explanation"]
                ),
                "recommendation_ids": [],
            }
            if not returned
            else None
        )
        return {
            "mapping_version": self.version,
            "observed_categories": returned,
            "no_observed_category": no_observed,
        }
