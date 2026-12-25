"""Phase 4.1 development-only error analysis and supplementary challenge evaluation."""

from __future__ import annotations

import csv
import hashlib
import json
import sys
import time
from collections import Counter
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import psutil
import sklearn

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ml.inference.predictor import SmsSpamPredictor
from ml.risk_engine.analysis_service import AnalysisService

ORIGINAL = ROOT / "data" / "synthetic" / "financial_scenarios.csv"
SUPPLEMENTARY = ROOT / "data" / "synthetic" / "phase4_1_supplementary_benign_challenges.csv"
LEVELS = ["HIGH_RISK", "MEDIUM_RISK", "LOW_OBSERVED_RISK", "INSUFFICIENT_EVIDENCE"]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def confusion(expected: list[str], observed: list[str]) -> dict[str, dict[str, int]]:
    matrix = {row: {column: 0 for column in LEVELS} for row in LEVELS}
    for expected_level, observed_level in zip(expected, observed):
        matrix[expected_level][observed_level] += 1
    return matrix


def load_original_development() -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    ids: set[str] = set()
    heldout_ids: set[str] = set()
    families: set[str] = set()
    heldout_families: set[str] = set()
    heldout_count = 0
    with ORIGINAL.open("r", encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            partition = row["synthetic_partition"]
            if partition == "development":
                if row["scenario_id"] in ids:
                    raise ValueError("Duplicate development scenario ID.")
                ids.add(row["scenario_id"])
                families.add(row["template_family"])
                rows.append(row)
            elif partition == "test":
                heldout_count += 1
                heldout_ids.add(row["scenario_id"])
                heldout_families.add(row["template_family"])
            else:
                raise ValueError("Unknown scenario partition.")
    if len(rows) != 60 or heldout_count != 40:
        raise ValueError("Unexpected original scenario partition counts.")
    if ids & heldout_ids or families & heldout_families:
        raise ValueError("Original partition integrity failed.")
    return rows


def map_expected(level: str) -> str:
    return {
        "low": "LOW_OBSERVED_RISK",
        "medium": "MEDIUM_RISK",
        "high": "HIGH_RISK",
        "insufficient": "INSUFFICIENT_EVIDENCE",
        "ambiguous": "INSUFFICIENT_EVIDENCE",
    }[level.strip().casefold()]


def evaluate_original() -> dict:
    predictor = SmsSpamPredictor.load()
    service = AnalysisService(predictor, ROOT)
    rows = load_original_development()
    expected: list[str] = []
    observed: list[str] = []
    under_high = 0
    over_low = 0
    failures: list[dict] = []
    indicator_failures = 0
    abstained = 0
    complete_latency: list[float] = []
    predictor_latency: list[float] = []
    rule_latency: list[float] = []
    url_latency: list[float] = []
    explanation_latency: list[float] = []

    for row in rows:
        started = time.perf_counter()
        result = service.analyse(row["synthetic_message"])
        complete_latency.append((time.perf_counter() - started) * 1000)
        components = result["component_duration_ms"]
        predictor_latency.append(components["model_prediction_ms"])
        rule_latency.append(components["financial_rule_ms"])
        url_latency.append(components["static_url_ms"])
        explanation_latency.append(components["model_explanation_ms"])
        expected_level = map_expected(row["expected_risk_behaviour"])
        observed_level = result["financial_risk"]["risk_level"]
        expected.append(expected_level)
        observed.append(observed_level)
        if observed_level == "INSUFFICIENT_EVIDENCE":
            abstained += 1
        if expected_level == "HIGH_RISK" and observed_level in {
            "LOW_OBSERVED_RISK",
            "INSUFFICIENT_EVIDENCE",
        }:
            under_high += 1
        if expected_level == "LOW_OBSERVED_RISK" and observed_level == "HIGH_RISK":
            over_low += 1
        if expected_level != observed_level:
            failures.append(
                {
                    "scenario_id": row["scenario_id"],
                    "expected": expected_level,
                    "observed": observed_level,
                    "category": row["scenario_category"],
                    "indicators": [
                        item["id"] for item in result["financial_indicators"]
                    ],
                    "url_features": result["url_analysis"]["features"],
                    "recommendations": [
                        item["id"] for item in result["recommendations"]
                    ],
                }
            )
        if not result["financial_indicators"]:
            indicator_failures += 1

    matrix = confusion(expected, observed)
    exact = sum(expected_level == observed_level for expected_level, observed_level in zip(expected, observed))
    return {
        "scenario_count": len(rows),
        "expected_distribution": dict(Counter(expected)),
        "observed_distribution": dict(Counter(observed)),
        "exact_agreement": exact,
        "confusion_matrix": matrix,
        "under_escalation_expected_high": under_high,
        "over_escalation_expected_low": over_low,
        "insufficient_evidence_frequency": abstained,
        "indicator_scenarios_with_no_text_match": indicator_failures,
        "disagreements": failures,
        "latency": {
            "complete_median_ms": float(np.median(complete_latency)),
            "complete_p95_ms": float(np.percentile(complete_latency, 95)),
            "model_median_ms": float(np.median(predictor_latency)),
            "rules_median_ms": float(np.median(rule_latency)),
            "url_median_ms": float(np.median(url_latency)),
            "explanation_median_ms": float(np.median(explanation_latency)),
        },
    }


def evaluate_supplementary(service: AnalysisService) -> dict:
    with SUPPLEMENTARY.open("r", encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    expected: list[str] = []
    observed: list[str] = []
    details: list[dict] = []
    latency: list[float] = []
    for row in rows:
        started = time.perf_counter()
        result = service.analyse(row["challenge_message"])
        latency.append((time.perf_counter() - started) * 1000)
        expected_level = map_expected(row["authored_expectation"])
        observed_level = result["financial_risk"]["risk_level"]
        expected.append(expected_level)
        observed.append(observed_level)
        details.append(
            {
                "challenge_id": row["challenge_id"],
                "expected": expected_level,
                "observed": observed_level,
                "risk_index": result["financial_risk"]["risk_index"],
                "indicators": [item["id"] for item in result["financial_indicators"]],
                "recommendations": [item["id"] for item in result["recommendations"]],
            }
        )
    return {
        "scenario_count": len(rows),
        "dataset_sha256": sha256(SUPPLEMENTARY),
        "expected_distribution": dict(Counter(expected)),
        "observed_distribution": dict(Counter(observed)),
        "exact_agreement": sum(a == b for a, b in zip(expected, observed)),
        "confusion_matrix": confusion(expected, observed),
        "details": details,
        "complete_median_ms": float(np.median(latency)),
        "complete_p95_ms": float(np.percentile(latency, 95)),
        "limitation": "Authored supplementary expectations require human review and are not real-world ground truth.",
    }


def main() -> None:
    original = evaluate_original()
    service = AnalysisService(SmsSpamPredictor.load(), ROOT)
    supplementary = evaluate_supplementary(service)
    output = ROOT / "reports" / "phase4_1"
    output.mkdir(parents=True, exist_ok=True)
    (output / "phase4_1_development_error_analysis.json").write_text(
        json.dumps(
            {
                "original_60": original,
                "supplementary_20": supplementary,
                "heldout_evaluated": False,
            },
            indent=2,
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
    )

    matrix = np.array(
        [
            [original["confusion_matrix"][row][column] for column in LEVELS]
            for row in LEVELS
        ]
    )
    figure, axis = plt.subplots(figsize=(8, 7))
    axis.imshow(matrix, cmap="Blues")
    axis.set_xticks(range(len(LEVELS)), LEVELS, rotation=45, ha="right")
    axis.set_yticks(range(len(LEVELS)), LEVELS)
    for i in range(len(LEVELS)):
        for j in range(len(LEVELS)):
            axis.text(j, i, matrix[i, j], ha="center", va="center")
    axis.set_xlabel("Predicted")
    axis.set_ylabel("Expected")
    axis.set_title("Phase 4.1 Original 60 Development Confusion Matrix")
    figure.tight_layout()
    figure.savefig(output / "phase4_1_original_confusion_matrix.png", dpi=150)
    figure.savefig(output / "phase4_1_original_confusion_matrix.pdf")
    plt.close(figure)

    print(
        json.dumps(
            {
                "original_exact_agreement": original["exact_agreement"],
                "under_escalation_expected_high": original[
                    "under_escalation_expected_high"
                ],
                "supplementary_exact_agreement": supplementary["exact_agreement"],
                "heldout_evaluated": False,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
