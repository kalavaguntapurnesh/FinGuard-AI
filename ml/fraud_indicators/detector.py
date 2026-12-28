"""Configuration-driven, transparent financial-message indicator matching."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import yaml

NEGATED_ACTION = re.compile(
    r"(?i)\b(?:never|do\s+not|don't|dont|must\s+not|should\s+not|cannot|can't)\s+$"
)
NEGATION_SENSITIVE_RULES = {
    "CREDENTIAL_REQUEST",
    "FINANCIAL_DATA_REQUEST",
    "PERSONAL_DATA_REQUEST",
    "PAYMENT_REQUEST",
    "UPFRONT_FEE_OR_REFUND",
    "LINKED_VERIFICATION",
    "QR_CODE_REQUEST",
    "SMS_APPROVAL_REQUEST",
    "REPLY_REQUEST",
    "MONEY_MOVEMENT_REQUEST",
    "FAKE_SUPPORT_CALLBACK",
    "PHONE_CONTACT_REQUEST",
    "SCREENSHOT_REQUEST",
    "DOCUMENT_REQUEST",
    "ATTACHMENT_REQUEST",
    "INVOICE_PAYMENT_PRESSURE",
}


class FinancialIndicatorDetector:
    def __init__(self, catalogue_path: Path) -> None:
        catalogue = yaml.safe_load(catalogue_path.read_text(encoding="utf-8"))
        if not isinstance(catalogue, dict) or not isinstance(
            catalogue.get("rules"), list
        ):
            if not isinstance(catalogue, dict) or not isinstance(
                catalogue.get("base_catalogue"), str
            ):
                raise ValueError("Financial indicator catalogue is malformed.")
            base_path = catalogue_path.parent / catalogue["base_catalogue"]
            catalogue = yaml.safe_load(base_path.read_text(encoding="utf-8"))
            if not isinstance(catalogue, dict):
                raise ValueError("Base financial indicator catalogue is malformed.")
            overrides = catalogue_path.read_text(encoding="utf-8")
            override_catalogue = yaml.safe_load(overrides)
            for rule_override in override_catalogue.get("rule_overrides", []):
                rule_id = str(rule_override["id"])
                for rule in catalogue["rules"]:
                    if str(rule["id"]) == rule_id:
                        rule.update(
                            {
                                key: value
                                for key, value in rule_override.items()
                                if key != "id"
                            }
                        )
                        break
                else:
                    raise ValueError(
                        f"Candidate override references unknown rule: {rule_id}"
                    )
            catalogue["rules"].extend(override_catalogue.get("additional_rules", []))
            if "catalogue_version" in override_catalogue:
                catalogue["catalogue_version"] = override_catalogue[
                    "catalogue_version"
                ]
            if "suppress_safe_context_rules" in override_catalogue:
                catalogue["suppress_safe_context_rules"] = override_catalogue[
                    "suppress_safe_context_rules"
                ]
            if "suppress_safe_context_categories" in override_catalogue:
                catalogue["suppress_safe_context_categories"] = override_catalogue[
                    "suppress_safe_context_categories"
                ]
        self.version = str(catalogue.get("catalogue_version", ""))
        self.default_rationale = str(
            catalogue.get(
                "default_rationale",
                "The pattern identifies a potentially concerning financial-action context.",
            )
        )
        self.default_limitations = str(
            catalogue.get(
                "default_limitations",
                "Pattern matching can miss or misclassify paraphrases and does not verify sender identity.",
            )
        )
        if not self.version:
            raise ValueError("Financial indicator catalogue has no version.")
        self.suppress_safe_context_rules = bool(
            catalogue.get("suppress_safe_context_rules", True)
        )
        self.suppress_safe_context_categories = {
            str(item)
            for item in catalogue.get("suppress_safe_context_categories", [])
        }
        self.recommendations: dict[str, str] = {}
        for key, value in catalogue.get("recommendations", {}).items():
            if not isinstance(value, dict) or not isinstance(value.get("text"), str):
                raise ValueError(f"Recommendation {key} is malformed.")
            self.recommendations[str(key)] = value["text"]

        self.rules: list[dict[str, Any]] = []
        seen_ids: set[str] = set()
        for rule in catalogue["rules"]:
            rule_id = str(rule["id"])
            if rule_id in seen_ids:
                raise ValueError(f"Duplicate financial indicator id: {rule_id}")
            seen_ids.add(rule_id)
            pattern = re.compile(str(rule["pattern"]))
            recommendation_ids = [str(item) for item in rule.get("recommendations", [])]
            missing = set(recommendation_ids) - self.recommendations.keys()
            if missing:
                raise ValueError(
                    f"Rule {rule_id} refers to unknown recommendations: {sorted(missing)}"
                )
            points = int(rule["points"])
            if points < 0:
                raise ValueError(f"Rule {rule_id} has negative points.")
            self.rules.append(
                {
                    "id": rule_id,
                    "category": str(rule["category"]),
                    "group": str(rule["group"]),
                    "points": points,
                    "description": str(rule["description"]),
                    "name": str(rule.get("name", rule_id.replace("_", " ").title())),
                    "rationale": str(rule.get("rationale", self.default_rationale)),
                    "known_limitations": str(
                        rule.get("known_limitations", self.default_limitations)
                    ),
                    "pattern": pattern,
                    "requires_url": bool(rule.get("requires_url", False)),
                    "recommendations": recommendation_ids,
                }
            )

    def detect(
        self, message: str, url_features: dict[str, int]
    ) -> list[dict[str, Any]]:
        matches: list[dict[str, Any]] = []
        safe_context = bool(
            re.search(
                r"(?i)\b(?:never ask|will never ask|never share|do not share|"
                r"no payment is required|no financial details|no unusual activity|"
                r"bill reminder|statement is available|no change to bank details)\b",
                message,
            )
        )
        for rule in self.rules:
            if rule["requires_url"] and not url_features["url_present"]:
                continue
            if safe_context and (
                (
                    self.suppress_safe_context_rules
                    and rule["category"] in {
                        "secret_request",
                        "financial_data_request",
                        "payment_request",
                        "invoice_payment",
                        "linked_verification",
                    }
                )
                or rule["category"] in self.suppress_safe_context_categories
            ):
                continue
            match = next(
                (
                    candidate
                    for candidate in rule["pattern"].finditer(message)
                    if not (
                        rule["id"] in NEGATION_SENSITIVE_RULES
                        and NEGATED_ACTION.search(
                            message[max(0, candidate.start() - 32) : candidate.start()]
                        )
                    )
                ),
                None,
            )
            if match is not None:
                matches.append(
                    {
                        "id": rule["id"],
                        "category": rule["category"],
                        "group": rule["group"],
                        "points": rule["points"],
                        "description": rule["description"],
                        "name": rule["name"],
                        "rationale": rule["rationale"],
                        "known_limitations": rule["known_limitations"],
                        "recommendations": list(rule["recommendations"]),
                        "source": "message_text",
                    }
                )
        return matches
