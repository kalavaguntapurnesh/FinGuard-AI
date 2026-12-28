"""Phase 9 independent held-out synthetic evaluation."""

from __future__ import annotations

import csv
import hashlib
import json
import re
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ml.evaluation.phase9_metrics import (
    abstention_summary,
    confusion_matrix,
    coverage,
    exact_agreement,
    over_escalation,
    per_class_metrics,
    under_escalation,
    wilson_interval,
)
from ml.inference.predictor import SmsSpamPredictor
from ml.preprocessing.url_features import extract_url_features
from ml.risk_engine.analysis_service import AnalysisService

SCENARIO_PATH = ROOT / "data" / "synthetic" / "financial_scenarios.csv"
SUPPLEMENTARY = ROOT / "data" / "synthetic" / "phase4_1_supplementary_benign_challenges.csv"
ORIGINAL_RISK = ROOT / "configs" / "phase4_risk.yaml"
ORIGINAL_INDICATORS = ROOT / "configs" / "financial_indicators.yaml"
REFINED_RISK = ROOT / "configs" / "phase7_2_refined_risk_v1.yaml"
REFINED_INDICATORS = ROOT / "configs" / "financial_indicators_phase7_2_candidate.yaml"
EVALUATION_CONFIG = ROOT / "configs" / "phase4_evaluation.yaml"
MODEL = ROOT / "models" / "phase3" / "selected_pipeline.joblib"
FROZEN_TEST = ROOT / "data" / "processed" / "uci_sms_spam_test.csv"
CATEGORY_MAPPING = ROOT / "configs" / "financial_threat_categories.yaml"
LEVELS = [
    "HIGH_RISK",
    "MEDIUM_RISK",
    "LOW_OBSERVED_RISK",
    "INSUFFICIENT_EVIDENCE",
]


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


def load_heldout() -> tuple[list[dict[str, str]], dict[str, Any]]:
    rows: list[dict[str, str]] = []
    ids: set[str] = set()
    families: set[str] = set()
    development_ids: set[str] = set()
    development_families: set[str] = set()
    with SCENARIO_PATH.open("r", encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            if row["synthetic_partition"] == "test":
                if row["scenario_id"] in ids:
                    raise ValueError("Duplicate held-out scenario ID.")
                ids.add(row["scenario_id"])
                families.add(row["template_family"])
                rows.append(row)
            elif row["synthetic_partition"] == "development":
                development_ids.add(row["scenario_id"])
                development_families.add(row["template_family"])
            else:
                raise ValueError("Unknown scenario partition.")
    if len(rows) != 40:
        raise ValueError(f"Expected 40 held-out scenarios; found {len(rows)}.")
    if ids & development_ids:
        raise ValueError("Held-out and development IDs overlap.")
    if families & development_families:
        raise ValueError("Held-out and development template families overlap.")
    metadata = hashlib.sha256()
    for row in rows:
        payload = json.dumps(
            [row["scenario_id"], row["template_family"]],
            ensure_ascii=True,
            separators=(",", ":"),
        )
        metadata.update(payload.encode("utf-8") + b"\n")
    digest = metadata.hexdigest()
    if digest != "689fb0088830e2b67a39df02a5e36b5207c527a6259991e7688101cffcf305bd":
        raise ValueError("Held-out metadata digest mismatch.")
    return rows, {
        "heldout_count": len(rows),
        "heldout_unique_ids": len(ids),
        "heldout_template_families": len(families),
        "heldout_metadata_sha256": digest,
        "partition_isolation_verified": True,
        "heldout_text_and_outcomes_read": True,
    }


def split_tags(value: str) -> list[str]:
    return [
        item.strip().casefold()
        for item in re.split(r"[|;,]", value)
        if item.strip()
    ]


def evaluate_approaches(
    heldout: list[dict[str, str]],
) -> tuple[dict[str, Any], dict[str, Any]]:
    predictor = SmsSpamPredictor.load()
    original = AnalysisService(
        predictor,
        ROOT,
        ORIGINAL_INDICATORS,
        ORIGINAL_RISK,
    )
    refined = AnalysisService(
        predictor,
        ROOT,
        REFINED_INDICATORS,
        REFINED_RISK,
    )
    evaluation_config = yaml.safe_load(EVALUATION_CONFIG.read_text(encoding="utf-8"))
    expectation_map = evaluation_config["development_expectation_map"]
    recommendation_patterns = evaluation_config["recommendation_expectation_patterns"]

    expected = [map_expected(row["expected_risk_behaviour"]) for row in heldout]
    approach_expected_counts = Counter(expected)
    approach_results: dict[str, Any] = {}
    predictions: dict[str, dict[str, Any]] = {}
    category_counts: Counter[str] = Counter()
    category_details: list[dict[str, Any]] = []
    category_latency: list[float] = []

    for row in heldout:
        original_result = original.analyse(row["synthetic_message"])
        refined_result = refined.analyse(row["synthetic_message"])

        spam_prediction = refined_result["spam_classification"]["prediction"]
        ml_only = "MEDIUM_RISK" if spam_prediction == "spam" else "LOW_OBSERVED_RISK"

        rules_level = refined_result["financial_risk"]["risk_level"]
        text_points = int(refined_result["financial_risk"]["text_indicator_points"])
        rules_only = (
            "HIGH_RISK"
            if text_points >= 55
            else "MEDIUM_RISK"
            if text_points >= 25
            else "LOW_OBSERVED_RISK"
        )

        no_url_features = {
            key: 0
            for key in refined_result["url_analysis"]["features"]
        }
        no_url = refined.risk_engine.assess(
            row["synthetic_message"],
            refined_result["spam_classification"],
            no_url_features,
            [
                {
                    "id": item["id"],
                    "category": item["category"],
                    "group": item["category"].replace("-", "_").lower(),
                    "points": item["points"],
                    "description": item["description"],
                }
                for item in refined_result["financial_indicators"]
            ],
        )

        e2 = ml_only
        e3 = rules_only
        e4 = no_url["risk_level"]
        e5 = original_result["financial_risk"]["risk_level"]
        e6 = refined_result["financial_risk"]["risk_level"]

        predictions.setdefault(row["scenario_id"], {})
        predictions[row["scenario_id"]] = {
            "E2": e2,
            "E3": e3,
            "E4": e4,
            "E5": e5,
            "E6": e6,
        }

        category_started = time.perf_counter()
        categories = refined.threat_categories.categorise(
            refined_result["financial_indicators"],
            refined_result["recommendations"],
            e6,
        )
        category_latency.append((time.perf_counter() - category_started) * 1000)
        ids = [item["id"] for item in categories["observed_categories"]]
        category_counts.update(ids)
        category_details.append(
            {
                "scenario_id": row["scenario_id"],
                "category_ids": "|".join(ids),
                "no_observed_category": categories["no_observed_category"] is not None,
            }
        )

    for approach in ("E2", "E3", "E4", "E5", "E6"):
        observed = [
            predictions[row["scenario_id"]][approach]
            for row in heldout
        ]
        agreement = exact_agreement(expected, observed)
        matrix = confusion_matrix(expected, observed)
        per_class = per_class_metrics(matrix)
        under = under_escalation(expected, observed)
        over = over_escalation(expected, observed)
        abstention = abstention_summary(observed)
        interval = wilson_interval(
            agreement["matched"],
            agreement["denominator"],
        )

        approach_results[approach] = {
            "exact_agreement": agreement,
            "agreement_wilson_95": interval,
            "confusion_matrix": matrix,
            "per_class_metrics": per_class,
            "under_escalation": under,
            "over_escalation": over,
            "abstention": abstention,
        }

    approach_pairs = [
        ("E3", "E4"),
        ("E4", "E6"),
        ("E5", "E6"),
        ("E3", "E6"),
    ]
    paired: list[dict[str, Any]] = []
    for left, right in approach_pairs:
        left_correct = []
        right_correct = []
        differences = []
        for row in heldout:
            scenario_id = row["scenario_id"]
            expected_level = map_expected(row["expected_risk_behaviour"])
            left_correct.append(
                predictions[scenario_id][left] == expected_level
            )
            right_correct.append(
                predictions[scenario_id][right] == expected_level
            )
            differences.append(
                int(right_correct[-1]) - int(left_correct[-1])
            )
        paired.append(
            {
                "left": left,
                "right": right,
                "left_correct": sum(left_correct),
                "right_correct": sum(right_correct),
                "difference_right_minus_left": sum(differences),
                "bootstrap": "not_run; 8 template families insufficient for broad generalisation",
            }
        )

    indicator_expected: list[list[str]] = []
    indicator_observed_original: list[list[str]] = []
    indicator_observed_refined: list[list[str]] = []
    recommendation_expected: list[list[str]] = []
    recommendation_observed_original: list[list[str]] = []
    recommendation_observed_refined: list[list[str]] = []
    heldout_details: list[dict[str, Any]] = []

    for row in heldout:
        original_result = original.analyse(row["synthetic_message"])
        refined_result = refined.analyse(row["synthetic_message"])
        expected_tags = split_tags(row["expected_indicators"])
        mapped_expected_indicators: set[str] = set()
        for tag in expected_tags:
            mapped_expected_indicators.update(
                expectation_map.get(tag, [])
            )
        original_ids = {
            item["id"]
            for item in original_result["financial_indicators"]
        } | {
            item["id"]
            for item in original_result["financial_risk"]["url_evidence"]
        }
        refined_ids = {
            item["id"]
            for item in refined_result["financial_indicators"]
        } | {
            item["id"]
            for item in refined_result["financial_risk"]["url_evidence"]
        }
        indicator_expected.append(sorted(mapped_expected_indicators))
        indicator_observed_original.append(sorted(original_ids))
        indicator_observed_refined.append(sorted(refined_ids))

        expected_actions: set[str] = set()
        for action, pattern in recommendation_patterns.items():
            if re.search(pattern, row["expected_protective_behaviour"], re.I):
                expected_actions.add(action)
        original_actions = {
            item["id"] for item in original_result["recommendations"]
        }
        refined_actions = {
            item["id"] for item in refined_result["recommendations"]
        }
        recommendation_expected.append(sorted(expected_actions))
        recommendation_observed_original.append(sorted(original_actions))
        recommendation_observed_refined.append(sorted(refined_actions))

        scenario_id = row["scenario_id"]
        heldout_details.append(
            {
                "scenario_id": scenario_id,
                "scenario_category": row["scenario_category"],
                "template_family": row["template_family"],
                "expected_risk_level": map_expected(row["expected_risk_behaviour"]),
                "approach_predictions": predictions[scenario_id],
                "category_ids": next(
                    item["category_ids"]
                    for item in category_details
                    if item["scenario_id"] == scenario_id
                ),
                "no_observed_category": next(
                    item["no_observed_category"]
                    for item in category_details
                    if item["scenario_id"] == scenario_id
                ),
                "missing_indicators_original": sorted(
                    set(mapped_expected_indicators) - original_ids
                ),
                "missing_indicators_refined": sorted(
                    set(mapped_expected_indicators) - refined_ids
                ),
            }
        )

    category_summary = {
        "scenario_count": len(heldout),
        "observed_category_scenarios": sum(
            bool(item["category_ids"])
            for item in category_details
        ),
        "no_category_scenarios": sum(
            item["no_observed_category"]
            for item in category_details
        ),
        "multiple_category_scenarios": sum(
            len(item["category_ids"].split("|"))
            if item["category_ids"]
            else 0
            for item in []
        ),
        "category_frequency": dict(sorted(category_counts.items())),
        "mapping_median_ms": float(np.median(category_latency)),
        "mapping_p95_ms": float(np.percentile(category_latency, 95)),
        "independent_category_labels": "not_available",
    }
    # Recalculate multi-category scenarios from category_details.
    category_summary["multiple_category_scenarios"] = sum(
        1
        for item in category_details
        if item["category_ids"] and "|" in item["category_ids"]
    )

    return {
        "approach_results": approach_results,
        "paired_comparisons": paired,
        "expected_distribution": dict(
            sorted(approach_expected_counts.items())
        ),
        "indicator_coverage_original": coverage(
            indicator_observed_original,
            indicator_expected,
        ),
        "indicator_coverage_refined": coverage(
            indicator_observed_refined,
            indicator_expected,
        ),
        "recommendation_coverage_original": coverage(
            recommendation_observed_original,
            recommendation_expected,
        ),
        "recommendation_coverage_refined": coverage(
            recommendation_observed_refined,
            recommendation_expected,
        ),
        "category_summary": category_summary,
        "scenario_details": heldout_details,
    }, {
        "candidate": refined,
        "original": original,
    }


def write_confusion(path: Path, title: str, matrix: dict[str, dict[str, int]]) -> None:
    values = np.array([[matrix[row][column] for column in LEVELS] for row in LEVELS])
    figure, axis = plt.subplots(figsize=(8, 7))
    image = axis.imshow(values, cmap="Blues")
    axis.set_xticks(range(len(LEVELS)), LEVELS, rotation=45, ha="right")
    axis.set_yticks(range(len(LEVELS)), LEVELS)
    for i in range(len(LEVELS)):
        for j in range(len(LEVELS)):
            axis.text(j, i, values[i, j], ha="center", va="center")
    axis.set_xlabel("Observed")
    axis.set_ylabel("Expected")
    axis.set_title(title)
    figure.colorbar(image, ax=axis)
    figure.tight_layout()
    figure.savefig(path.with_suffix(".png"), dpi=150)
    figure.savefig(path.with_suffix(".pdf"))
    plt.close(figure)


def main() -> None:
    heldout, partition = load_heldout()
    results, services = evaluate_approaches(heldout)

    output = ROOT / "reports" / "phase9"
    (output / "tables").mkdir(parents=True, exist_ok=True)
    (output / "figures").mkdir(parents=True, exist_ok=True)

    (output / "tables" / "heldout_predictions.csv").write_text(
        "",
        encoding="utf-8",
    )
    with (output / "tables" / "heldout_predictions.csv").open(
        "w",
        encoding="utf-8",
        newline="",
    ) as stream:
        fieldnames = [
            "scenario_id",
            "scenario_category",
            "template_family",
            "expected_risk_level",
            "E2",
            "E3",
            "E4",
            "E5",
            "E6",
            "category_ids",
            "no_observed_category",
            "missing_indicators_original",
            "missing_indicators_refined",
        ]
        writer = csv.DictWriter(stream, fieldnames=fieldnames)
        writer.writeheader()
        for detail in results["scenario_details"]:
            writer.writerow(
                {
                    "scenario_id": detail["scenario_id"],
                    "scenario_category": detail["scenario_category"],
                    "template_family": detail["template_family"],
                    "expected_risk_level": detail["expected_risk_level"],
                    "E2": detail["approach_predictions"]["E2"],
                    "E3": detail["approach_predictions"]["E3"],
                    "E4": detail["approach_predictions"]["E4"],
                    "E5": detail["approach_predictions"]["E5"],
                    "E6": detail["approach_predictions"]["E6"],
                    "category_ids": detail["category_ids"],
                    "no_observed_category": detail["no_observed_category"],
                    "missing_indicators_original": "|".join(
                        detail["missing_indicators_original"]
                    ),
                    "missing_indicators_refined": "|".join(
                        detail["missing_indicators_refined"]
                    ),
                }
            )

    summary = {
        "phase": "9",
        "scope": "exact 40 held-out synthetic scenarios",
        "heldout_evaluated": True,
        "first_heldout_access_record": "reports/evidence/phase9_pre_evaluation_freeze.json",
        "partition": partition,
        "expected_distribution": results["expected_distribution"],
        "approach_results": results["approach_results"],
        "paired_comparisons": results["paired_comparisons"],
        "indicator_coverage_original": results["indicator_coverage_original"],
        "indicator_coverage_refined": results["indicator_coverage_refined"],
        "recommendation_coverage_original": results["recommendation_coverage_original"],
        "recommendation_coverage_refined": results["recommendation_coverage_refined"],
        "category_summary": results["category_summary"],
        "checksums": {
            "historical_model": sha256(MODEL),
            "frozen_historical_test": sha256(FROZEN_TEST),
            "original_risk": sha256(ORIGINAL_RISK),
            "original_indicators": sha256(ORIGINAL_INDICATORS),
            "refined_risk": sha256(REFINED_RISK),
            "refined_indicators": sha256(REFINED_INDICATORS),
            "category_mapping": sha256(CATEGORY_MAPPING),
            "synthetic_dataset": sha256(SCENARIO_PATH),
        },
    }
    (output / "results_summary.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    (output / "tables" / "risk_confusion_matrices.json").write_text(
        json.dumps(
            {
                approach: data["confusion_matrix"]
                for approach, data in results["approach_results"].items()
            },
            indent=2,
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
    )
    (output / "tables" / "experiment_summary.csv").write_text(
        "approach,exact_matches,denominator,agreement_rate,high_expected,high_under_escalation,high_to_medium,high_to_low,high_to_insufficient,abstentions,coverage\n"
        + "".join(
            (
                f"{approach},{data['exact_agreement']['matched']},"
                f"{data['exact_agreement']['denominator']},"
                f"{data['exact_agreement']['agreement']},"
                f"{data['under_escalation']['high_expected']},"
                f"{data['under_escalation']['total_under_escalation']},"
                f"{data['under_escalation']['high_to_medium']},"
                f"{data['under_escalation']['high_to_low']},"
                f"{data['under_escalation']['high_to_insufficient']},"
                f"{data['abstention']['count']},{data['abstention']['coverage']}\n"
            )
            for approach, data in results["approach_results"].items()
        ),
        encoding="utf-8",
    )
    (output / "tables" / "paired_comparisons.csv").write_text(
        "left,right,left_correct,right_correct,difference_right_minus_left\n"
        + "".join(
            f"{item['left']},{item['right']},{item['left_correct']},"
            f"{item['right_correct']},{item['difference_right_minus_left']}\n"
            for item in results["paired_comparisons"]
        ),
        encoding="utf-8",
    )
    (output / "tables" / "under_escalation_summary.csv").write_text(
        "approach,high_expected,total_under_escalation,high_to_medium,high_to_low,high_to_insufficient,rate\n"
        + "".join(
            f"{approach},{data['under_escalation']['high_expected']},"
            f"{data['under_escalation']['total_under_escalation']},"
            f"{data['under_escalation']['high_to_medium']},"
            f"{data['under_escalation']['high_to_low']},"
            f"{data['under_escalation']['high_to_insufficient']},"
            f"{data['under_escalation']['rate']}\n"
            for approach, data in results["approach_results"].items()
        ),
        encoding="utf-8",
    )
    (output / "tables" / "recommendation_coverage.csv").write_text(
        "configuration,matched_occurrences,expected_occurrences,coverage,missing,additional\n"
        f"original,{results['recommendation_coverage_original']['matched_occurrences']},"
        f"{results['recommendation_coverage_original']['expected_occurrences']},"
        f"{results['recommendation_coverage_original']['coverage']},"
        f"{'|'.join(results['recommendation_coverage_original']['missing'])},"
        f"{'|'.join(results['recommendation_coverage_original']['additional'])}\n"
        f"refined,{results['recommendation_coverage_refined']['matched_occurrences']},"
        f"{results['recommendation_coverage_refined']['expected_occurrences']},"
        f"{results['recommendation_coverage_refined']['coverage']},"
        f"{'|'.join(results['recommendation_coverage_refined']['missing'])},"
        f"{'|'.join(results['recommendation_coverage_refined']['additional'])}\n",
        encoding="utf-8",
    )
    (output / "tables" / "indicator_coverage.csv").write_text(
        "configuration,matched_occurrences,expected_occurrences,coverage,missing,additional\n"
        f"original,{results['indicator_coverage_original']['matched_occurrences']},"
        f"{results['indicator_coverage_original']['expected_occurrences']},"
        f"{results['indicator_coverage_original']['coverage']},"
        f"{'|'.join(results['indicator_coverage_original']['missing'])},"
        f"{'|'.join(results['indicator_coverage_original']['additional'])}\n"
        f"refined,{results['indicator_coverage_refined']['matched_occurrences']},"
        f"{results['indicator_coverage_refined']['expected_occurrences']},"
        f"{results['indicator_coverage_refined']['coverage']},"
        f"{'|'.join(results['indicator_coverage_refined']['missing'])},"
        f"{'|'.join(results['indicator_coverage_refined']['additional'])}\n",
        encoding="utf-8",
    )
    (output / "tables" / "category_summary.csv").write_text(
        "category_id,count\n"
        + "".join(
            f"{category_id},{count}\n"
            for category_id, count in results["category_summary"]["category_frequency"].items()
        ),
        encoding="utf-8",
    )
    with (output / "tables" / "heldout_error_analysis.csv").open(
        "w",
        encoding="utf-8",
        newline="",
    ) as stream:
        writer = csv.writer(stream)
        writer.writerow(
            [
                "scenario_id",
                "expected_risk_level",
                "approach_predictions",
                "e6_error_category",
                "category_ids",
                "missing_indicators_original",
                "missing_indicators_refined",
            ]
        )
        for item in results["scenario_details"]:
            expected = item["expected_risk_level"]
            e6 = item["approach_predictions"]["E6"]
            if expected == e6:
                category = "matched"
            elif expected == "HIGH_RISK" and e6 != "HIGH_RISK":
                category = "high_under_escalation"
            elif expected in {"LOW_OBSERVED_RISK", "INSUFFICIENT_EVIDENCE"} and e6 in {"MEDIUM_RISK", "HIGH_RISK"}:
                category = "over_escalation"
            else:
                category = "risk_level_mismatch"
            writer.writerow(
                [
                    item["scenario_id"],
                    expected,
                    json.dumps(item["approach_predictions"], sort_keys=True),
                    category,
                    item["category_ids"],
                    "|".join(item["missing_indicators_original"]),
                    "|".join(item["missing_indicators_refined"]),
                ]
            )

    agreement = [
        results["approach_results"][approach]["exact_agreement"]["agreement"]
        for approach in ("E2", "E3", "E4", "E5", "E6")
    ]
    figure, axis = plt.subplots(figsize=(9, 5))
    axis.bar(["ML-only", "Rules-only", "Hybrid no URL", "Original hybrid", "Refined hybrid"], agreement)
    axis.set_ylim(0, 1)
    axis.set_ylabel("Exact held-out agreement")
    axis.set_title("Phase 9 Held-Out Synthetic Ablation")
    figure.tight_layout()
    figure.savefig(output / "figures" / "phase9_heldout_ablation.png", dpi=150)
    figure.savefig(output / "figures" / "phase9_heldout_ablation.pdf")
    plt.close(figure)

    for approach in ("E2", "E3", "E4", "E5", "E6"):
        write_confusion(
            output / "figures" / f"phase9_{approach.lower()}_confusion_matrix",
            f"Phase 9 {approach} Held-Out Confusion Matrix",
            results["approach_results"][approach]["confusion_matrix"],
        )

    under = [
        results["approach_results"][approach]["under_escalation"]["total_under_escalation"]
        for approach in ("E2", "E3", "E4", "E5", "E6")
    ]
    figure, axis = plt.subplots(figsize=(9, 5))
    axis.bar(["ML-only", "Rules-only", "Hybrid no URL", "Original hybrid", "Refined hybrid"], under)
    axis.set_ylabel("High-risk under-escalations")
    axis.set_title("Phase 9 High-Risk Under-Escalation")
    figure.tight_layout()
    figure.savefig(output / "figures" / "phase9_high_risk_under_escalation.png", dpi=150)
    figure.savefig(output / "figures" / "phase9_high_risk_under_escalation.pdf")
    plt.close(figure)

    print(
        json.dumps(
            {
                "heldout_count": len(heldout),
                "heldout_distribution": summary["expected_distribution"],
                "results": {
                    approach: data["exact_agreement"]
                    for approach, data in results["approach_results"].items()
                },
                "heldout_evaluated": True,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
