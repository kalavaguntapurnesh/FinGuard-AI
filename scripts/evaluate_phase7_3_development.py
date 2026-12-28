"""Phase 7.3 presentation-only category verification on development scenarios."""

from __future__ import annotations

import csv
import hashlib
import json
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ml.inference.predictor import SmsSpamPredictor
from ml.risk_engine.analysis_service import AnalysisService
from scripts.evaluate_phase4_development import load_development_scenarios

ORIGINAL = ROOT / "data" / "synthetic" / "financial_scenarios.csv"
SUPPLEMENTARY = ROOT / "data" / "synthetic" / "phase4_1_supplementary_benign_challenges.csv"
MODEL = ROOT / "models" / "phase3" / "selected_pipeline.joblib"
TEST_CSV = ROOT / "data" / "processed" / "uci_sms_spam_test.csv"
CANDIDATE_RISK = ROOT / "configs" / "phase7_2_refined_risk_v1.yaml"
CANDIDATE_CATALOGUE = ROOT / "configs" / "financial_indicators_phase7_2_candidate.yaml"
CATEGORY_MAPPING = ROOT / "configs" / "financial_threat_categories.yaml"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def map_expected(value: str) -> str:
    return {
        "low": "LOW_OBSERVED_RISK",
        "medium": "MEDIUM_RISK",
        "high": "HIGH_RISK",
        "insufficient": "INSUFFICIENT_EVIDENCE",
        "ambiguous": "INSUFFICIENT_EVIDENCE",
    }[value.strip().casefold()]


def evaluate_original_development(service: AnalysisService) -> dict[str, Any]:
    rows, partition = load_development_scenarios(
        ORIGINAL,
        expected_counts=(60, 40),
    )
    expected: list[str] = []
    observed: list[str] = []
    category_counts: Counter[str] = Counter()
    no_category_count = 0
    multi_category_count = 0
    mapping_latency: list[float] = []
    details: list[dict[str, Any]] = []

    for row in rows:
        result = service.analyse(row["synthetic_message"])
        risk = result["financial_risk"]
        expected_level = map_expected(row["expected_risk_behaviour"])
        observed_level = risk["risk_level"]
        expected.append(expected_level)
        observed.append(observed_level)

        categories = result["financial_threat_categories"]
        category_ids = [
            item["id"] for item in categories["observed_categories"]
        ]
        if len(category_ids) > 1:
            multi_category_count += 1
        if category_ids:
            category_counts.update(category_ids)
        else:
            no_category_count += 1

        started = time.perf_counter()
        repeated = service.threat_categories.categorise(
            result["financial_indicators"],
            result["recommendations"],
            risk["risk_level"],
        )
        mapping_latency.append((time.perf_counter() - started) * 1000)
        if repeated != categories:
            raise RuntimeError("Category mapping was not deterministic.")

        details.append(
            {
                "scenario_id": row["scenario_id"],
                "expected_risk_level": expected_level,
                "observed_risk_level": observed_level,
                "risk_index": risk["risk_index"],
                "spam_prediction": result["spam_classification"]["prediction"],
                "observed_category_ids": "|".join(category_ids),
                "no_observed_category": categories["no_observed_category"]
                is not None,
                "recommendation_ids": "|".join(
                    item["id"] for item in result["recommendations"]
                ),
            }
        )

    exact = sum(a == b for a, b in zip(expected, observed))
    high_under = sum(
        a == "HIGH_RISK"
        and b in {"MEDIUM_RISK", "LOW_OBSERVED_RISK", "INSUFFICIENT_EVIDENCE"}
        for a, b in zip(expected, observed)
    )
    return {
        "scenario_count": len(rows),
        "exact_agreement": exact,
        "agreement_rate": exact / len(rows),
        "high_risk_under_escalation": high_under,
        "category_distribution": dict(sorted(category_counts.items())),
        "no_category_count": no_category_count,
        "multi_category_count": multi_category_count,
        "mapping_median_ms": float(
            __import__("numpy").median(mapping_latency)
        ),
        "mapping_p95_ms": float(
            __import__("numpy").percentile(mapping_latency, 95)
        ),
        "partition": partition,
        "details": details,
    }


def evaluate_supplementary(service: AnalysisService) -> dict[str, Any]:
    with SUPPLEMENTARY.open("r", encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    expected: list[str] = []
    observed: list[str] = []
    category_counts: Counter[str] = Counter()
    no_category_count = 0
    details: list[dict[str, Any]] = []
    for row in rows:
        result = service.analyse(row["challenge_message"])
        expected_level = map_expected(row["authored_expectation"])
        observed_level = result["financial_risk"]["risk_level"]
        expected.append(expected_level)
        observed.append(observed_level)
        categories = result["financial_threat_categories"]
        ids = [item["id"] for item in categories["observed_categories"]]
        if ids:
            category_counts.update(ids)
        else:
            no_category_count += 1
        details.append(
            {
                "challenge_id": row["challenge_id"],
                "expected_risk_level": expected_level,
                "observed_risk_level": observed_level,
                "risk_index": result["financial_risk"]["risk_index"],
                "observed_category_ids": "|".join(ids),
                "no_observed_category": categories["no_observed_category"]
                is not None,
            }
        )
    exact = sum(a == b for a, b in zip(expected, observed))
    low_to_high = sum(
        a == "LOW_OBSERVED_RISK" and b == "HIGH_RISK"
        for a, b in zip(expected, observed)
    )
    return {
        "scenario_count": len(rows),
        "exact_agreement": exact,
        "agreement_rate": exact / len(rows),
        "low_risk_false_escalation_to_high": low_to_high,
        "category_distribution": dict(sorted(category_counts.items())),
        "no_category_count": no_category_count,
        "details": details,
    }


def main() -> None:
    predictor = SmsSpamPredictor.load()
    service = AnalysisService(
        predictor,
        ROOT,
        CANDIDATE_CATALOGUE,
        CANDIDATE_RISK,
    )
    original = evaluate_original_development(service)
    supplementary = evaluate_supplementary(service)

    output = ROOT / "reports" / "phase7_3"
    (output / "tables").mkdir(parents=True, exist_ok=True)
    (output / "figures").mkdir(parents=True, exist_ok=True)
    (output / "phase7_3_category_evaluation.json").write_text(
        json.dumps(
            {
                "phase": "7.3",
                "heldout_evaluated": False,
                "original_60": original,
                "supplementary_20": supplementary,
                "checksums": {
                    "historical_model_sha256": sha256(MODEL),
                    "frozen_historical_test_sha256": sha256(TEST_CSV),
                    "selected_risk_config_sha256": sha256(CANDIDATE_RISK),
                    "selected_indicator_catalogue_sha256": sha256(CANDIDATE_CATALOGUE),
                    "category_mapping_sha256": sha256(CATEGORY_MAPPING),
                },
            },
            indent=2,
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
    )
    for name, result in (
        ("original_60", original),
        ("supplementary_20", supplementary),
    ):
        with (output / "tables" / f"phase7_3_{name}_categories.csv").open(
            "w",
            encoding="utf-8",
            newline="",
        ) as stream:
            writer = csv.DictWriter(
                stream,
                fieldnames=result["details"][0].keys(),
            )
            writer.writeheader()
            writer.writerows(result["details"])

    print(
        json.dumps(
            {
                "exact_agreement": original["exact_agreement"],
                "supplementary_agreement": supplementary["exact_agreement"],
                "high_risk_under_escalation": original[
                    "high_risk_under_escalation"
                ],
                "category_mapping_deterministic": True,
                "heldout_evaluated": False,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
