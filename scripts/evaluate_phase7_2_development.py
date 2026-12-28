"""Phase 7.2 development-only risk refinement evaluation."""

from __future__ import annotations

import csv
import hashlib
import json
import platform
import re
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np
import psutil
import sklearn
import yaml

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ml.inference.predictor import SmsSpamPredictor
from ml.preprocessing.url_features import extract_url_features
from ml.risk_engine.analysis_service import AnalysisService
from scripts.evaluate_phase4_development import load_development_scenarios

ORIGINAL = ROOT / "data" / "synthetic" / "financial_scenarios.csv"
SUPPLEMENTARY = ROOT / "data" / "synthetic" / "phase4_1_supplementary_benign_challenges.csv"
ORIGINAL_CATALOGUE = ROOT / "configs" / "financial_indicators.yaml"
ORIGINAL_RISK = ROOT / "configs" / "phase4_risk.yaml"
CANDIDATE_CATALOGUE = ROOT / "configs" / "financial_indicators_phase7_2_candidate.yaml"
CANDIDATE_RISK = ROOT / "configs" / "phase7_2_refined_risk_v1.yaml"
EVALUATION_CONFIG = ROOT / "configs" / "phase4_evaluation.yaml"
LEVELS = ["HIGH_RISK", "MEDIUM_RISK", "LOW_OBSERVED_RISK", "INSUFFICIENT_EVIDENCE"]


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


def confusion(expected: list[str], observed: list[str]) -> dict[str, dict[str, int]]:
    matrix = {row: {column: 0 for column in LEVELS} for row in LEVELS}
    for expected_level, observed_level in zip(expected, observed):
        matrix[expected_level][observed_level] += 1
    return matrix


def percentile(values: list[float], percentile_value: float) -> float:
    return float(np.percentile(values, percentile_value))


def evaluate_service(
    service: AnalysisService,
    rows: list[dict[str, str]],
    expectation_map: dict[str, list[str]],
    recommendation_patterns: dict[str, str],
) -> dict[str, Any]:
    expected: list[str] = []
    observed: list[str] = []
    scenario_rows: list[dict[str, Any]] = []
    latencies: list[float] = []
    ablations: dict[str, Counter[str]] = {
        "ml_only": Counter(),
        "rules_only": Counter(),
        "hybrid_without_url": Counter(),
        "complete_hybrid": Counter(),
    }
    ablation_agreement = {key: 0 for key in ablations}

    expected_actions_total = 0
    covered_actions_total = 0
    mapped_tags_total = 0
    detected_tags_total = 0

    for row in rows:
        started = time.perf_counter()
        result = service.analyse(row["synthetic_message"])
        latencies.append((time.perf_counter() - started) * 1000)
        risk = result["financial_risk"]
        expected_level = map_expected(row["expected_risk_behaviour"])
        observed_level = risk["risk_level"]
        expected.append(expected_level)
        observed.append(observed_level)

        actual_ids = {
            item["id"] for item in result["financial_indicators"]
        } | {item["id"] for item in risk["url_evidence"]}
        expected_tags = [
            item.strip().casefold()
            for item in re.split(r"[|;,]", row["expected_indicators"])
            if item.strip()
        ]
        detected_tags: list[str] = []
        for tag in expected_tags:
            mapped = set(expectation_map.get(tag, []))
            if not mapped:
                continue
            mapped_tags_total += 1
            if mapped & actual_ids:
                detected_tags.append(tag)
                detected_tags_total += 1

        expected_actions = set()
        for action, pattern in recommendation_patterns.items():
            if re.search(pattern, row["expected_protective_behaviour"], re.I):
                expected_actions.add(action)
        actual_actions = {item["id"] for item in result["recommendations"]}
        expected_actions_total += len(expected_actions)
        covered_actions_total += len(expected_actions & actual_actions)

        ml_only = (
            "MEDIUM_RISK"
            if result["spam_classification"]["prediction"] == "spam"
            else "LOW_OBSERVED_RISK"
        )
        text_points = int(risk["text_indicator_points"])
        rules_only = (
            "HIGH_RISK"
            if text_points >= 55
            else "MEDIUM_RISK"
            if text_points >= 25
            else "LOW_OBSERVED_RISK"
        )
        no_url_features = {
            key: 0
            for key in result["url_analysis"]["features"]
        }
        no_url = service.risk_engine.assess(
            row["synthetic_message"],
            result["spam_classification"],
            no_url_features,
            [
                {
                    "id": item["id"],
                    "category": item["category"],
                    "group": item["category"].replace("-", "_").lower(),
                    "points": item["points"],
                    "description": item["description"],
                }
                for item in result["financial_indicators"]
            ],
        )
        outputs = {
            "ml_only": ml_only,
            "rules_only": rules_only,
            "hybrid_without_url": no_url["risk_level"],
            "complete_hybrid": observed_level,
        }
        for key, output in outputs.items():
            ablations[key][output] += 1
            if output == expected_level:
                ablation_agreement[key] += 1

        disagreement = expected_level != observed_level
        scenario_rows.append(
            {
                "scenario_id": row["scenario_id"],
                "scenario_category": row["scenario_category"],
                "expected_risk_behaviour": expected_level,
                "observed_risk_level": observed_level,
                "risk_index": risk["risk_index"],
                "abstained": risk["abstained"],
                "spam_prediction": result["spam_classification"]["prediction"],
                "text_indicator_points": risk["text_indicator_points"],
                "url_indicator_points": risk["url_indicator_points"],
                "spam_support_points": risk["spam_support_points"],
                "combination_points": risk["combination_points"],
                "combination_evidence": "|".join(risk["combination_evidence"]),
                "matched_indicator_ids": "|".join(sorted(actual_ids)),
                "missing_expected_indicator_tags": "|".join(
                    sorted(set(expected_tags) - set(detected_tags))
                ),
                "url_indicators": "|".join(
                    item["id"] for item in risk["url_evidence"]
                ),
                "contextual_safeguards": "|".join(
                    item["id"]
                    for item in result["financial_indicators"]
                    if item["category"] == "legitimate_context"
                ),
                "recommendation_ids": "|".join(
                    item["id"] for item in result["recommendations"]
                ),
                "disagreement": disagreement,
            }
        )

    high_under = sum(
        expected_level == "HIGH_RISK"
        and observed_level in {
            "MEDIUM_RISK",
            "LOW_OBSERVED_RISK",
            "INSUFFICIENT_EVIDENCE",
        }
        for expected_level, observed_level in zip(expected, observed)
    )
    high_medium = sum(
        expected_level == "HIGH_RISK" and observed_level == "MEDIUM_RISK"
        for expected_level, observed_level in zip(expected, observed)
    )
    high_low = sum(
        expected_level == "HIGH_RISK"
        and observed_level in {"LOW_OBSERVED_RISK", "INSUFFICIENT_EVIDENCE"}
        for expected_level, observed_level in zip(expected, observed)
    )
    low_over_high = sum(
        expected_level == "LOW_OBSERVED_RISK" and observed_level == "HIGH_RISK"
        for expected_level, observed_level in zip(expected, observed)
    )
    exact = sum(a == b for a, b in zip(expected, observed))
    return {
        "scenario_count": len(rows),
        "expected_distribution": dict(Counter(expected)),
        "observed_distribution": dict(Counter(observed)),
        "exact_agreement": exact,
        "agreement_rate": exact / len(rows),
        "confusion_matrix": confusion(expected, observed),
        "high_risk_under_escalation": high_under,
        "high_to_medium": high_medium,
        "high_to_low_or_abstain": high_low,
        "low_risk_over_escalation_to_high": low_over_high,
        "abstention_count": sum(level == "INSUFFICIENT_EVIDENCE" for level in observed),
        "abstention_rate": sum(level == "INSUFFICIENT_EVIDENCE" for level in observed) / len(rows),
        "indicator_coverage": (
            detected_tags_total / mapped_tags_total if mapped_tags_total else None
        ),
        "recommendation_coverage": (
            covered_actions_total / expected_actions_total
            if expected_actions_total
            else None
        ),
        "ablations": {
            key: {
                "exact_agreement": ablation_agreement[key],
                "agreement_rate": ablation_agreement[key] / len(rows),
                "risk_level_counts": dict(counts),
            }
            for key, counts in ablations.items()
        },
        "latency": {
            "median_ms": float(np.median(latencies)),
            "p95_ms": percentile(latencies, 95),
        },
        "scenario_rows": scenario_rows,
    }


def evaluate_supplementary(service: AnalysisService) -> dict[str, Any]:
    with SUPPLEMENTARY.open("r", encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    expected: list[str] = []
    observed: list[str] = []
    details: list[dict[str, Any]] = []
    latencies: list[float] = []
    for row in rows:
        started = time.perf_counter()
        result = service.analyse(row["challenge_message"])
        latencies.append((time.perf_counter() - started) * 1000)
        expected_level = map_expected(row["authored_expectation"])
        observed_level = result["financial_risk"]["risk_level"]
        expected.append(expected_level)
        observed.append(observed_level)
        details.append(
            {
                "challenge_id": row["challenge_id"],
                "template_family": row["template_family"],
                "expected_risk_behaviour": expected_level,
                "observed_risk_level": observed_level,
                "risk_index": result["financial_risk"]["risk_index"],
                "matched_indicator_ids": "|".join(
                    item["id"] for item in result["financial_indicators"]
                ),
                "recommendation_ids": "|".join(
                    item["id"] for item in result["recommendations"]
                ),
            }
        )
    return {
        "scenario_count": len(rows),
        "exact_agreement": sum(a == b for a, b in zip(expected, observed)),
        "agreement_rate": sum(a == b for a, b in zip(expected, observed)) / len(rows),
        "confusion_matrix": confusion(expected, observed),
        "low_risk_over_escalation_to_high": sum(
            a == "LOW_OBSERVED_RISK" and b == "HIGH_RISK"
            for a, b in zip(expected, observed)
        ),
        "abstention_count": sum(level == "INSUFFICIENT_EVIDENCE" for level in observed),
        "median_ms": float(np.median(latencies)),
        "p95_ms": percentile(latencies, 95),
        "details": details,
    }


def save_confusion(path: Path, title: str, matrix: dict[str, dict[str, int]]) -> None:
    values = np.array([[matrix[row][column] for column in LEVELS] for row in LEVELS])
    figure, axis = plt.subplots(figsize=(8, 7))
    image = axis.imshow(values, cmap="Blues")
    axis.set_xticks(range(len(LEVELS)), LEVELS, rotation=45, ha="right")
    axis.set_yticks(range(len(LEVELS)), LEVELS)
    for i in range(len(LEVELS)):
        for j in range(len(LEVELS)):
            axis.text(j, i, values[i, j], ha="center", va="center")
    figure.colorbar(image, ax=axis)
    axis.set_xlabel("Observed")
    axis.set_ylabel("Expected")
    axis.set_title(title)
    figure.tight_layout()
    figure.savefig(path.with_suffix(".png"), dpi=150)
    figure.savefig(path.with_suffix(".pdf"))
    plt.close(figure)


def main() -> None:
    output = ROOT / "reports" / "phase7_2"
    (output / "tables").mkdir(parents=True, exist_ok=True)
    (output / "figures").mkdir(parents=True, exist_ok=True)

    development, partition = load_development_scenarios(
        ORIGINAL,
        expected_counts=(60, 40),
    )
    evaluation = yaml.safe_load(EVALUATION_CONFIG.read_text(encoding="utf-8"))
    predictor = SmsSpamPredictor.load()
    original = AnalysisService(predictor, ROOT)
    original.warmup = None
    original.analyse("Fictional Meridian Bank: warm-up review.")
    candidate = AnalysisService(
        predictor,
        ROOT,
        CANDIDATE_CATALOGUE,
        CANDIDATE_RISK,
    )
    candidate.analyse("Fictional Meridian Bank: warm-up review.")

    original_result = evaluate_service(
        original,
        development,
        evaluation["development_expectation_map"],
        evaluation["recommendation_expectation_patterns"],
    )
    candidate_result = evaluate_service(
        candidate,
        development,
        evaluation["development_expectation_map"],
        evaluation["recommendation_expectation_patterns"],
    )
    original_supplementary = evaluate_supplementary(original)
    candidate_supplementary = evaluate_supplementary(candidate)

    for name, result in (
        ("original", original_result),
        ("candidate", candidate_result),
    ):
        with (output / "tables" / f"phase7_2_{name}_scenario_error_analysis.csv").open(
            "w",
            encoding="utf-8",
            newline="",
        ) as stream:
            writer = csv.DictWriter(stream, fieldnames=result["scenario_rows"][0].keys())
            writer.writeheader()
            writer.writerows(result["scenario_rows"])

    (output / "tables" / "phase7_2_supplementary_evaluation.csv").write_text(
        "\n".join(
            [
                "challenge_id,template_family,expected_risk_behaviour,original_observed,candidate_observed,original_risk_index,candidate_risk_index",
                *[
                    ",".join(
                        [
                            detail["challenge_id"],
                            detail["template_family"],
                            detail["expected_risk_behaviour"],
                            next(
                                item["observed_risk_level"]
                                for item in original_supplementary["details"]
                                if item["challenge_id"] == detail["challenge_id"]
                            ),
                            detail["observed_risk_level"],
                            str(
                                next(
                                    item["risk_index"]
                                    for item in original_supplementary["details"]
                                    if item["challenge_id"] == detail["challenge_id"]
                                )
                            ),
                            str(detail["risk_index"]),
                        ]
                    )
                    for detail in candidate_supplementary["details"]
                ],
            ]
        )
        + "\n",
        encoding="utf-8",
    )

    save_confusion(
        output / "figures" / "phase7_2_original_confusion_matrix",
        "Phase 7.2 Original Development Confusion Matrix",
        original_result["confusion_matrix"],
    )
    save_confusion(
        output / "figures" / "phase7_2_candidate_confusion_matrix",
        "Phase 7.2 Candidate Development Confusion Matrix",
        candidate_result["confusion_matrix"],
    )

    ablation_keys = ["ml_only", "rules_only", "hybrid_without_url", "complete_hybrid"]
    ablation_labels = ["ML-only", "Rules-only", "Hybrid no URL", "Complete hybrid"]
    figure, axis = plt.subplots(figsize=(9, 5))
    x = np.arange(len(ablation_keys))
    axis.bar(
        x - 0.18,
        [original_result["ablations"][key]["agreement_rate"] for key in ablation_keys],
        0.36,
        label="Original",
    )
    axis.bar(
        x + 0.18,
        [candidate_result["ablations"][key]["agreement_rate"] for key in ablation_keys],
        0.36,
        label="Candidate",
    )
    axis.set_xticks(x, ablation_labels)
    axis.set_ylim(0, 1)
    axis.set_ylabel("Exact agreement")
    axis.set_title("Phase 7.2 Development Ablation")
    axis.legend()
    figure.tight_layout()
    figure.savefig(output / "figures" / "phase7_2_ablation_comparison.png", dpi=150)
    figure.savefig(output / "figures" / "phase7_2_ablation_comparison.pdf")
    plt.close(figure)

    figure, axis = plt.subplots(figsize=(7, 4.5))
    axis.bar(
        ["Original", "Candidate"],
        [
            original_result["high_risk_under_escalation"],
            candidate_result["high_risk_under_escalation"],
        ],
    )
    axis.set_ylabel("High-risk under-escalations")
    axis.set_title("Phase 7.2 High-Risk Under-Escalation")
    figure.tight_layout()
    figure.savefig(output / "figures" / "phase7_2_high_risk_under_escalation.png", dpi=150)
    figure.savefig(output / "figures" / "phase7_2_high_risk_under_escalation.pdf")
    plt.close(figure)

    report = {
        "phase": "7.2",
        "scope": "development and supplementary scenarios only",
        "heldout_evaluated": False,
        "partition": partition,
        "original_60": original_result,
        "candidate_60": candidate_result,
        "original_supplementary_20": original_supplementary,
        "candidate_supplementary_20": candidate_supplementary,
        "checksums": {
            "historical_model_sha256": predictor.model_sha256,
            "frozen_historical_test_sha256": sha256(
                ROOT / "data" / "processed" / "uci_sms_spam_test.csv"
            ),
            "original_indicator_catalogue_sha256": sha256(ORIGINAL_CATALOGUE),
            "original_risk_config_sha256": sha256(ORIGINAL_RISK),
            "candidate_indicator_catalogue_sha256": sha256(CANDIDATE_CATALOGUE),
            "candidate_risk_config_sha256": sha256(CANDIDATE_RISK),
            "development_scenario_sha256": sha256(ORIGINAL),
            "supplementary_scenario_sha256": sha256(SUPPLEMENTARY),
        },
        "selection": {
            "objective": "improve high-risk escalation without deterioration of supplementary benign/ambiguous cases",
            "decision": (
                "SELECT REFINED CONFIGURATION"
                if (
                    candidate_result["exact_agreement"] > original_result["exact_agreement"]
                    and candidate_result["high_risk_under_escalation"] < original_result["high_risk_under_escalation"]
                    and candidate_supplementary["exact_agreement"] >= original_supplementary["exact_agreement"]
                )
                else "RETAIN ORIGINAL CONFIGURATION"
            ),
        },
    }
    (output / "phase7_2_development_evaluation.json").write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    (output / "phase7_2_configuration_selection.json").write_text(
        json.dumps(
            {
                "selected_configuration": "phase7_2-refined-risk-v1",
                "selected_indicator_catalogue": "financial-indicators-phase7_2-candidate-v1",
                "decision": report["selection"]["decision"],
                "model_checksum": predictor.model_sha256,
                "frozen_historical_test_checksum": sha256(
                    ROOT / "data" / "processed" / "uci_sms_spam_test.csv"
                ),
                "original_risk_config_checksum": sha256(ORIGINAL_RISK),
                "candidate_risk_config_checksum": sha256(CANDIDATE_RISK),
                "candidate_indicator_catalogue_checksum": sha256(CANDIDATE_CATALOGUE),
                "heldout_evaluated": False,
                "historical_threshold": 0.5,
            },
            indent=2,
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
    )
    (output / "tables" / "phase7_2_ablation_comparison.csv").write_text(
        "configuration,ml_only,rules_only,hybrid_without_url,complete_hybrid\n"
        + "original,"
        + ",".join(
            str(original_result["ablations"][key]["exact_agreement"])
            for key in ablation_keys
        )
        + "\n"
        + "candidate,"
        + ",".join(
            str(candidate_result["ablations"][key]["exact_agreement"])
            for key in ablation_keys
        )
        + "\n",
        encoding="utf-8",
    )

    root_cause_counts: dict[str, dict[str, int]] = {
        "original": Counter(),
        "candidate": Counter(),
    }
    for name, result in (
        ("original", original_result),
        ("candidate", candidate_result),
    ):
        for row in result["scenario_rows"]:
            if not row["disagreement"]:
                continue
            if row["contextual_safeguards"]:
                category = "legitimate_context_suppression"
            elif not row["matched_indicator_ids"]:
                category = "missing_financial_indicator"
            elif row["expected_risk_behaviour"] == "HIGH_RISK" and (
                row["risk_index"] is None or int(row["risk_index"]) < 55
            ):
                category = "threshold_or_weight_deficit"
            elif row["url_indicators"] and int(row["text_indicator_points"]) == 0:
                category = "url_or_context_overdependence"
            elif row["combination_evidence"] == "":
                category = "missing_evidence_grouping"
            else:
                category = "ambiguous_authored_expectation"
            root_cause_counts[name][category] += 1

    root_cause_categories = sorted(
        set(root_cause_counts["original"]) | set(root_cause_counts["candidate"])
    )
    with (output / "tables" / "phase7_2_root_cause_frequency.csv").open(
        "w",
        encoding="utf-8",
        newline="",
    ) as stream:
        writer = csv.DictWriter(
            stream,
            fieldnames=["root_cause", "original_count", "candidate_count"],
        )
        writer.writeheader()
        for category in root_cause_categories:
            writer.writerow(
                {
                    "root_cause": category,
                    "original_count": root_cause_counts["original"][category],
                    "candidate_count": root_cause_counts["candidate"][category],
                }
            )

    with (output / "tables" / "phase7_2_original_refined_comparison.csv").open(
        "w",
        encoding="utf-8",
        newline="",
    ) as stream:
        writer = csv.DictWriter(
            stream,
            fieldnames=[
                "metric",
                "original",
                "candidate",
                "denominator",
            ],
        )
        writer.writeheader()
        for metric, original_value, candidate_value, denominator in (
            (
                "exact_agreement",
                original_result["exact_agreement"],
                candidate_result["exact_agreement"],
                original_result["scenario_count"],
            ),
            (
                "high_risk_under_escalation",
                original_result["high_risk_under_escalation"],
                candidate_result["high_risk_under_escalation"],
                49,
            ),
            (
                "supplementary_exact_agreement",
                original_supplementary["exact_agreement"],
                candidate_supplementary["exact_agreement"],
                20,
            ),
            (
                "recommendation_coverage",
                original_result["recommendation_coverage"],
                candidate_result["recommendation_coverage"],
                "author-written action occurrences",
            ),
            (
                "indicator_coverage",
                original_result["indicator_coverage"],
                candidate_result["indicator_coverage"],
                "mapped indicator occurrences",
            ),
        ):
            writer.writerow(
                {
                    "metric": metric,
                    "original": original_value,
                    "candidate": candidate_value,
                    "denominator": denominator,
                }
            )

    with (output / "tables" / "phase7_2_latency_comparison.csv").open(
        "w",
        encoding="utf-8",
        newline="",
    ) as stream:
        writer = csv.DictWriter(
            stream,
            fieldnames=["configuration", "median_ms", "p95_ms", "analysis_count"],
        )
        writer.writeheader()
        writer.writerow(
            {
                "configuration": "original",
                "median_ms": original_result["latency"]["median_ms"],
                "p95_ms": original_result["latency"]["p95_ms"],
                "analysis_count": 60,
            }
        )
        writer.writerow(
            {
                "configuration": "candidate",
                "median_ms": candidate_result["latency"]["median_ms"],
                "p95_ms": candidate_result["latency"]["p95_ms"],
                "analysis_count": 60,
            }
        )

    figure, axis = plt.subplots(figsize=(8, 4.5))
    categories = LEVELS
    x = np.arange(len(categories))
    axis.bar(
        x - 0.18,
        [
            original_result["observed_distribution"].get(category, 0)
            for category in categories
        ],
        0.36,
        label="Original",
    )
    axis.bar(
        x + 0.18,
        [
            candidate_result["observed_distribution"].get(category, 0)
            for category in categories
        ],
        0.36,
        label="Candidate",
    )
    axis.set_xticks(x, categories, rotation=15)
    axis.set_ylabel("Scenario count")
    axis.set_title("Phase 7.2 Observed Risk Distribution")
    axis.legend()
    figure.tight_layout()
    figure.savefig(output / "figures" / "phase7_2_risk_distribution.png", dpi=150)
    figure.savefig(output / "figures" / "phase7_2_risk_distribution.pdf")
    plt.close(figure)

    figure, axis = plt.subplots(figsize=(7, 4.5))
    axis.bar(
        ["Original", "Candidate"],
        [
            original_result["latency"]["median_ms"],
            candidate_result["latency"]["median_ms"],
        ],
    )
    axis.set_ylabel("Median in-process milliseconds")
    axis.set_title("Phase 7.2 Development Latency")
    figure.tight_layout()
    figure.savefig(output / "figures" / "phase7_2_latency_comparison.png", dpi=150)
    figure.savefig(output / "figures" / "phase7_2_latency_comparison.pdf")
    plt.close(figure)

    print(
        json.dumps(
            {
                "original_exact_agreement": original_result["exact_agreement"],
                "candidate_exact_agreement": candidate_result["exact_agreement"],
                "original_high_under": original_result["high_risk_under_escalation"],
                "candidate_high_under": candidate_result["high_risk_under_escalation"],
                "original_supplementary": original_supplementary["exact_agreement"],
                "candidate_supplementary": candidate_supplementary["exact_agreement"],
                "decision": report["selection"]["decision"],
                "heldout_evaluated": False,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
