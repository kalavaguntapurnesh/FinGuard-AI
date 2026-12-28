"""Provisional deterministic financial-risk policy; it is not a fraud probability."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

URL_DESCRIPTIONS = {
    "ip_host_indicator": "A URL host is an IP address.",
    "punycode_indicator": "A URL host contains a punycode label.",
    "unusual_host_indicator": "A URL host contains unusual characters.",
    "userinfo_indicator": "A URL contains user information in its authority section.",
    "nonstandard_port_indicator": "A URL uses a non-standard port for its scheme.",
    "malformed_url_indicator": "A URL could not be parsed as a normal host.",
}


class FinancialRiskEngine:
    def __init__(self, policy_path: Path) -> None:
        policy = yaml.safe_load(policy_path.read_text(encoding="utf-8"))
        if not isinstance(policy, dict):
            raise ValueError("Financial risk policy is malformed.")
        self.version = str(policy["policy_version"])
        self.score_policy = policy["score"]
        self.url_policy = policy["url_points"]
        self.medium_minimum = int(self.score_policy["medium_minimum"])
        self.high_minimum = int(self.score_policy["high_minimum"])
        self.combination_points = policy.get("combination_points", [])
        self.context_poor = policy.get("context_poor", {})
        if not 0 <= self.medium_minimum < self.high_minimum <= 100:
            raise ValueError("Financial risk thresholds are inconsistent.")

    def assess(
        self,
        message: str,
        spam_prediction: dict[str, Any],
        url_features: dict[str, int],
        matched_indicators: list[dict[str, Any]],
    ) -> dict[str, Any]:
        text_group_scores: dict[str, int] = {}
        legitimate_context = any(
            item["category"] == "legitimate_context" for item in matched_indicators
        )
        for item in matched_indicators:
            if item["category"] == "legitimate_context":
                continue
            if legitimate_context and item["category"] in {
                "secret_request",
                "financial_data_request",
                "payment_request",
                "invoice_payment",
                "linked_verification",
                "transaction_notice_context",
            }:
                continue
            text_group_scores[item["group"]] = max(
                text_group_scores.get(item["group"], 0), int(item["points"])
            )
        maximum = int(self.score_policy["maximum"])
        financial_points = min(maximum, sum(text_group_scores.values()))
        matched_categories = {
            str(item["category"]) for item in matched_indicators
        }
        matched_groups = {
            str(item["group"]) for item in matched_indicators
        }
        combination_points = 0
        combination_ids: list[str] = []
        for combination in self.combination_points:
            required_categories = {
                str(item) for item in combination.get("categories", [])
            }
            required_groups = {
                str(item) for item in combination.get("groups", [])
            }
            category_match = (
                not required_categories
                or required_categories.issubset(matched_categories)
            )
            group_match = (
                not required_groups
                or required_groups.issubset(matched_groups)
            )
            if category_match and group_match:
                bonus = int(combination["points"])
                if combination_points + bonus <= maximum:
                    combination_points += bonus
                    combination_ids.append(str(combination["id"]))
        financial_points = min(
            maximum,
            financial_points + combination_points,
        )

        url_group_scores: dict[str, int] = {}
        url_evidence: list[dict[str, Any]] = []
        if url_features["url_present"]:
            url_evidence.append(
                {
                    "id": "URL_PRESENT",
                    "description": "One or more URLs were detected; presence alone is not evidence of maliciousness.",
                    "value": int(url_features["url_count"]),
                    "points": 0,
                }
            )
        for group, settings in self.url_policy.items():
            indicators = [str(item) for item in settings.get("indicators", [])]
            active = [
                indicator
                for indicator in indicators
                if int(url_features.get(indicator, 0)) > 0
            ]
            if group == "host_structure" and int(
                url_features["subdomain_count"]
            ) >= int(settings.get("minimum_subdomains", 0)):
                active.append("subdomain_count")
            if group == "insecure_scheme":
                active = (
                    ["non_https_scheme"]
                    if url_features["url_present"]
                    and url_features["https_url_count"] == 0
                    else []
                )
            if not active:
                continue
            points = int(settings["points"])
            url_group_scores[group] = points
            for indicator in active:
                url_evidence.append(
                    {
                        "id": indicator.upper(),
                        "description": URL_DESCRIPTIONS.get(
                            indicator,
                            (
                                "The URL uses at least the configured number of subdomain labels."
                                if indicator == "subdomain_count"
                                else "The URL uses a non-HTTPS scheme."
                            ),
                        ),
                        "value": int(
                            url_features.get(
                                indicator,
                                url_features["subdomain_count"]
                                if indicator == "subdomain_count"
                                else 1,
                            )
                        ),
                        "points": points,
                    }
                )

        url_points = sum(url_group_scores.values())
        spam_support_points = 0
        if (
            spam_prediction["prediction"] == "spam"
            and financial_points
            >= int(self.score_policy["spam_support_requires_financial_points"])
        ):
            spam_support_points = int(self.score_policy["spam_support_points"])

        score = min(maximum, financial_points + url_points + spam_support_points)
        if legitimate_context and financial_points == 0:
            url_points = 0
            spam_support_points = 0
            score = 0
        context_poor = False
        weak_categories = {
            str(item)
            for item in self.context_poor.get("weak_categories", [])
        }
        strong_categories = {
            str(item)
            for item in self.context_poor.get("strong_categories", [])
        }
        if (
            weak_categories
            and matched_categories
            and matched_categories.issubset(weak_categories)
            and not (matched_categories & strong_categories)
            and url_points == 0
            and financial_points == 0
        ):
            account_only = matched_categories == {"account_context"}
            institution_url_only = (
                matched_categories == {"claimed_sender_context"}
                and url_features["url_present"] == 1
            )
            context_poor = account_only or institution_url_only
        alphabetic_characters = sum(character.isalpha() for character in message)
        insufficient = (
            (
                alphabetic_characters
                < int(
                    self.score_policy[
                        "insufficient_evidence_minimum_alphabetic_characters"
                    ]
                )
                and financial_points == 0
                and url_points == 0
            )
            or (
                url_features.get("malformed_url_indicator", 0) == 1
                and financial_points == 0
            )
            or (
                len(message.strip()) <= 20
                and financial_points == 0
                and url_points == 0
                and spam_prediction["prediction"] == "ham"
            )
            or context_poor
        )
        if insufficient:
            level = "INSUFFICIENT_EVIDENCE"
            score_value: int | None = None
            summary = "There is too little message evidence for a useful financial-risk assessment."
        elif score >= self.high_minimum:
            level = "HIGH_RISK"
            score_value = score
            summary = "Multiple or strong configured indicators warrant caution; this is not a fraud determination."
        elif score >= self.medium_minimum:
            level = "MEDIUM_RISK"
            score_value = score
            summary = "Configured indicators warrant independent verification; this is not a fraud determination."
        else:
            level = "LOW_OBSERVED_RISK"
            score_value = score
            summary = "No configured high-risk combination was detected; this does not establish that the message is safe."

        return {
            "policy_version": self.version,
            "risk_level": level,
            "risk_index": score_value,
            "risk_index_is_probability": False,
            "summary": summary,
            "text_indicator_points": financial_points,
            "url_indicator_points": url_points,
            "spam_support_points": spam_support_points,
            "combination_points": combination_points,
            "combination_evidence": combination_ids,
            "text_group_scores": text_group_scores,
            "url_evidence": url_evidence,
            "abstained": insufficient,
        }
