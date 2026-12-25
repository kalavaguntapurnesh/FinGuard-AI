"""Evaluate Phase 4 only on the development partition of authored scenarios."""

from __future__ import annotations

import csv
import hashlib
import json
import platform
import re
import statistics
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import matplotlib.pyplot as plt
import numpy as np
import psutil
import sklearn
import yaml

from ml.inference.predictor import SmsSpamPredictor
from ml.risk_engine.analysis_service import AnalysisService

SCENARIO_PATH = ROOT / "data" / "synthetic" / "financial_scenarios.csv"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def load_development_scenarios(
    path: Path,
    expected_counts: tuple[int, int] | None = (60, 40),
) -> tuple[list[dict[str, str]], dict[str, Any]]:
    development: list[dict[str, str]] = []
    development_ids: set[str] = set()
    heldout_ids: set[str] = set()
    development_families: set[str] = set()
    heldout_families: set[str] = set()
    heldout_metadata_digest = hashlib.sha256()
    heldout_count = 0

    with path.open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            if row["synthetic_partition"] == "development":
                record = {
                    key: row[key]
                    for key in (
                        "scenario_id",
                        "scenario_category",
                        "template_family",
                        "synthetic_partition",
                        "synthetic_message",
                        "expected_indicators",
                        "expected_protective_behaviour",
                        "expected_risk_behaviour",
                    )
                }
                if record["scenario_id"] in development_ids:
                    raise ValueError("Development scenario IDs must be unique.")
                development_ids.add(record["scenario_id"])
                development_families.add(record["template_family"])
                development.append(record)
            elif row["synthetic_partition"] == "test":
                heldout_count += 1
                scenario_id = row["scenario_id"]
                if scenario_id in heldout_ids:
                    raise ValueError("Held-out scenario IDs must be unique.")
                family = row["template_family"]
                heldout_ids.add(scenario_id)
                heldout_families.add(family)
                metadata = json.dumps(
                    [scenario_id, family], ensure_ascii=True, separators=(",", ":")
                )
                heldout_metadata_digest.update(metadata.encode("utf-8") + b"\n")
            else:
                raise ValueError("Scenario partition must be development or test.")

    if (
        expected_counts is not None
        and (len(development), heldout_count) != expected_counts
    ):
        raise ValueError(
            f"Expected {expected_counts[0]} development and {expected_counts[1]} "
            f"held-out scenarios; found "
            f"{len(development)} and {heldout_count}."
        )
    if development_ids & heldout_ids:
        raise ValueError("Scenario IDs overlap between development and held-out data.")
    if development_families & heldout_families:
        raise ValueError("Template families overlap between partitions.")

    return development, {
        "development_count": len(development),
        "development_template_family_count": len(development_families),
        "heldout_count": heldout_count,
        "heldout_template_family_count": len(heldout_families),
        "heldout_metadata_sha256": heldout_metadata_digest.hexdigest(),
        "heldout_content_accessed": False,
        "partition_isolation_verified": True,
    }


def _split_tags(value: str) -> list[str]:
    return [
        item.strip().casefold()
        for item in re.split(r"[|;,]", value)
        if item.strip()
    ]


def _expected_recommendations(
    text: str, patterns: dict[str, str]
) -> set[str]:
    return {
        recommendation_id
        for recommendation_id, pattern in patterns.items()
        if re.search(pattern, text)
    }


def run_evaluation() -> dict[str, Any]:
    scenarios, partition_metadata = load_development_scenarios(SCENARIO_PATH)
    indicator_config_path = ROOT / "configs" / "financial_indicators.yaml"
    risk_config_path = ROOT / "configs" / "phase4_risk.yaml"
    evaluation_config_path = ROOT / "configs" / "phase4_evaluation.yaml"
    evaluation_config = yaml.safe_load(
        evaluation_config_path.read_text(encoding="utf-8")
    )
    expectation_map = evaluation_config["development_expectation_map"]
    recommendation_patterns = evaluation_config[
        "recommendation_expectation_patterns"
    ]

    process = psutil.Process()
    rss_before_mb = process.memory_info().rss / (1024 * 1024)
    load_started = time.perf_counter()
    predictor = SmsSpamPredictor.load()
    service = AnalysisService(predictor, ROOT)
    model_service_load_ms = (time.perf_counter() - load_started) * 1000
    service.analyse(
        "Fictional Meridian Bank: a sample message for warm-up only."
    )

    latency_ms: list[float] = []
    model_latency_ms: list[float] = []
    rule_latency_ms: list[float] = []
    url_latency_ms: list[float] = []
    explanation_latency_ms: list[float] = []
    rows: list[dict[str, Any]] = []
    expected_risk_counts: Counter[str] = Counter()
    observed_risk_counts: Counter[str] = Counter()
    expected_tag_counts: Counter[str] = Counter()
    matched_tag_counts: Counter[str] = Counter()
    expected_action_counts: Counter[str] = Counter()
    covered_action_counts: Counter[str] = Counter()
    exact_matches = 0
    non_abstained = 0
    abstained = 0
    caution_detected = 0
    indicator_total = 0
    indicator_mapped = 0
    indicator_detected = 0
    ablation_counts: dict[str, Counter[str]] = {
        "ml_only": Counter(),
        "rules_only": Counter(),
        "hybrid_without_url": Counter(),
        "complete_hybrid": Counter(),
    }
    ablation_agreement: dict[str, int] = {
        key: 0 for key in ablation_counts
    }

    for scenario in scenarios:
        started = time.perf_counter()
        result = service.analyse(scenario["synthetic_message"])
        latency_ms.append((time.perf_counter() - started) * 1000)
        component_times = result["component_duration_ms"]
        model_latency_ms.append(component_times["model_prediction_ms"])
        rule_latency_ms.append(component_times["financial_rule_ms"])
        url_latency_ms.append(component_times["static_url_ms"])
        explanation_latency_ms.append(component_times["model_explanation_ms"])

        expected_risk_raw = scenario["expected_risk_behaviour"].strip().casefold()
        expected_risk = {
            "low": "LOW_OBSERVED_RISK",
            "medium": "MEDIUM_RISK",
            "high": "HIGH_RISK",
            "insufficient_evidence": "INSUFFICIENT_EVIDENCE",
        }[expected_risk_raw]
        risk = result["financial_risk"]
        observed_risk = str(risk["risk_level"])
        expected_risk_counts[expected_risk] += 1
        observed_risk_counts[observed_risk] += 1
        expected_tags = _split_tags(scenario["expected_indicators"])
        actual_ids = {
            item["id"] for item in result["financial_indicators"]
        } | {item["id"] for item in risk["url_evidence"]}
        tag_hits: list[str] = []
        for tag in expected_tags:
            indicator_total += 1
            expected_tag_counts[tag] += 1
            mapped_ids = set(expectation_map.get(tag, []))
            if not mapped_ids:
                continue
            indicator_mapped += 1
            if mapped_ids & actual_ids:
                indicator_detected += 1
                matched_tag_counts[tag] += 1
                tag_hits.append(tag)

        expected_actions = _expected_recommendations(
            scenario["expected_protective_behaviour"], recommendation_patterns
        )
        actual_actions = {
            item["id"] for item in result["recommendations"]
        }
        expected_action_counts.update(expected_actions)
        covered_actions = expected_actions & actual_actions
        covered_action_counts.update(covered_actions)

        if risk["abstained"]:
            abstained += 1
        else:
            non_abstained += 1
            if observed_risk == expected_risk:
                exact_matches += 1
        if observed_risk in {"MEDIUM_RISK", "HIGH_RISK"}:
            caution_detected += 1

        ml_only = (
            "MEDIUM_RISK"
            if result["spam_classification"]["prediction"] == "spam"
            else "LOW_OBSERVED_RISK"
        )
        text_group_scores: dict[str, int] = {}
        for item in result["financial_indicators"]:
            text_group_scores[item["category"]] = max(
                text_group_scores.get(item["category"], 0), int(item["points"])
            )
        rules_points = sum(text_group_scores.values())
        rules_only = (
            "HIGH_RISK"
            if rules_points >= 55
            else "MEDIUM_RISK"
            if rules_points >= 25
            else "LOW_OBSERVED_RISK"
        )
        no_url = dict(risk)
        no_url_features = dict(result["url_analysis"]["features"])
        no_url_features = {key: 0 for key in no_url_features}
        no_url_assessment = service.risk_engine.assess(
            scenario["synthetic_message"],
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
        hybrid_without_url = no_url_assessment["risk_level"]

        ablation_outputs = {
            "ml_only": ml_only,
            "rules_only": rules_only,
            "hybrid_without_url": hybrid_without_url,
            "complete_hybrid": observed_risk,
        }
        for key, output in ablation_outputs.items():
            ablation_counts[key][output] += 1
            if output == expected_risk:
                ablation_agreement[key] += 1

        rows.append(
            {
                "scenario_id": scenario["scenario_id"],
                "scenario_category": scenario["scenario_category"],
                "expected_risk_behaviour": expected_risk,
                "observed_risk_level": observed_risk,
                "risk_index": risk["risk_index"],
                "abstained": risk["abstained"],
                "expected_indicator_tags": "|".join(expected_tags),
                "matched_expected_indicator_tags": "|".join(tag_hits),
                "actual_indicator_ids": "|".join(sorted(actual_ids)),
                "expected_action_ids": "|".join(sorted(expected_actions)),
                "all_recommendation_ids": "|".join(sorted(actual_actions)),
                "recommended_action_ids": "|".join(
                    sorted(actual_actions & expected_actions)
                ),
            }
        )

    coverage = non_abstained / len(scenarios)
    expected_tag_coverage = (
        indicator_detected / indicator_mapped if indicator_mapped else None
    )
    expected_action_total = sum(expected_action_counts.values())
    recommendation_coverage = (
        sum(covered_action_counts.values()) / expected_action_total
        if expected_action_total
        else None
    )
    latencies_sorted = sorted(latency_ms)
    report = {
        "scope": "development partition only; not empirical fraud performance",
        "partition": partition_metadata,
        "checksums": {
            "synthetic_dataset_sha256": sha256_file(SCENARIO_PATH),
            "model_sha256": predictor.model_sha256,
            "risk_policy_sha256": sha256_file(risk_config_path),
            "indicator_catalogue_sha256": sha256_file(indicator_config_path),
            "evaluation_config_sha256": sha256_file(evaluation_config_path),
        },
        "synthetic_expectation_alignment": {
            "expected_risk_counts": dict(expected_risk_counts),
            "observed_risk_counts": dict(observed_risk_counts),
            "exact_risk_agreement_non_abstained": exact_matches,
            "non_abstained_count": non_abstained,
            "abstained_count": abstained,
            "coverage": coverage,
            "exact_errors_among_non_abstained": non_abstained - exact_matches,
            "expected_caution_cases_detected": caution_detected,
            "false_escalation_measure": None,
            "false_escalation_limitation": (
                "No low-risk development cases were authored; specificity and benign "
                "false-escalation are unavailable."
            ),
        },
        "authored_indicator_tag_coverage": {
            "expected_tag_occurrences": indicator_total,
            "mapped_tag_occurrences": indicator_mapped,
            "detected_mapped_tag_occurrences": indicator_detected,
            "coverage": expected_tag_coverage,
            "counts_by_tag": {
                tag: {
                    "expected": count,
                    "mapped": int(tag in expectation_map),
                    "matched": matched_tag_counts[tag],
                }
                for tag, count in sorted(expected_tag_counts.items())
            },
        },
        "authored_recommendation_coverage": {
            "expected_action_occurrences": expected_action_total,
            "covered_action_occurrences": sum(covered_action_counts.values()),
            "coverage": recommendation_coverage,
            "counts_by_action": {
                action: {
                    "expected": count,
                    "covered": covered_action_counts[action],
                }
                for action, count in sorted(expected_action_counts.items())
            },
            "interpretation": "Coverage is against author-written synthetic expectations, not human-reviewed advice quality.",
        },
        "development_ablation": {
            "mapping_limitations": (
                "ML-only maps spam/ham to cautious/low risk and is not fraud performance. "
                "Rules-only maps deduplicated text-indicator points to the same heuristic "
                "25/55 thresholds. These mappings are not independently validated fraud labels."
            ),
            "results": {
                key: {
                    "risk_level_counts": dict(counts),
                    "exact_agreement_count": ablation_agreement[key],
                    "coverage": 1.0,
                    "agreement_rate": ablation_agreement[key] / len(scenarios),
                }
                for key, counts in ablation_counts.items()
            },
        },
        "in_process_performance": {
            "boundary": "warm, in-process analysis call; excludes model/service startup, API, database, client and network time",
            "analysis_count": len(latency_ms),
            "model_service_load_ms": model_service_load_ms,
            "latency_p50_ms": float(np.percentile(latencies_sorted, 50)),
            "latency_p95_ms": float(np.percentile(latencies_sorted, 95)),
            "latency_p99_ms": float(np.percentile(latencies_sorted, 99)),
            "mean_latency_ms": statistics.mean(latencies_sorted),
            "serial_throughput_messages_per_second": (
                len(latency_ms) / (sum(latency_ms) / 1000)
            ),
            "component_median_ms": {
                "model_prediction": float(np.median(model_latency_ms)),
                "financial_rules": float(np.median(rule_latency_ms)),
                "static_url": float(np.median(url_latency_ms)),
                "model_explanation": float(np.median(explanation_latency_ms)),
            },
            "component_p95_ms": {
                "model_prediction": float(np.percentile(model_latency_ms, 95)),
                "financial_rules": float(np.percentile(rule_latency_ms, 95)),
                "static_url": float(np.percentile(url_latency_ms, 95)),
                "model_explanation": float(np.percentile(explanation_latency_ms, 95)),
            },
            "rss_before_mb": rss_before_mb,
            "rss_after_mb": process.memory_info().rss / (1024 * 1024),
            "hardware": {
                "os": platform.platform(),
                "cpu_model": platform.processor() or "not reported by OS",
                "logical_cpu_count": psutil.cpu_count(logical=True),
                "physical_cpu_count": psutil.cpu_count(logical=False),
                "system_ram_gb": round(
                    psutil.virtual_memory().total / (1024**3), 2
                ),
            },
            "software": {
                "python": sys.version.split()[0],
                "scikit_learn": sklearn.__version__,
                "pytest": __import__("pytest").__version__,
                "numpy": np.__version__,
            },
            "not_a_concurrency_or_api_load_test": True,
        },
    }
    return {"summary": report, "scenario_rows": rows}


def _write_outputs(result: dict[str, Any]) -> None:
    output_root = ROOT / "reports" / "phase4"
    table_root = output_root / "tables"
    figure_root = output_root / "figures"
    output_root.mkdir(parents=True, exist_ok=True)
    table_root.mkdir(parents=True, exist_ok=True)
    figure_root.mkdir(parents=True, exist_ok=True)

    summary = result["summary"]
    (output_root / "phase4_development_summary.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    with (table_root / "phase4_development_by_scenario.csv").open(
        "w", encoding="utf-8", newline=""
    ) as stream:
        writer = csv.DictWriter(stream, fieldnames=result["scenario_rows"][0].keys())
        writer.writeheader()
        writer.writerows(result["scenario_rows"])

    lock = {
        "phase": "Phase 4",
        "risk_policy_version": "phase4-provisional-risk-v1",
        "development_evaluation_completed": True,
        "heldout_evaluation_performed": False,
        "frozen_before_any_heldout_evaluation": True,
        "heldout_count": summary["partition"]["heldout_count"],
        "heldout_metadata_sha256": summary["partition"][
            "heldout_metadata_sha256"
        ],
        "synthetic_dataset_sha256": summary["checksums"][
            "synthetic_dataset_sha256"
        ],
        "model_sha256": summary["checksums"]["model_sha256"],
        "risk_policy_sha256": summary["checksums"]["risk_policy_sha256"],
        "indicator_catalogue_sha256": summary["checksums"][
            "indicator_catalogue_sha256"
        ],
        "evaluation_config_sha256": summary["checksums"][
            "evaluation_config_sha256"
        ],
    }
    (output_root / "phase4_lock.json").write_text(
        json.dumps(lock, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )

    categories = [
        "HIGH_RISK",
        "MEDIUM_RISK",
        "LOW_OBSERVED_RISK",
        "INSUFFICIENT_EVIDENCE",
    ]
    expected = summary["synthetic_expectation_alignment"]["expected_risk_counts"]
    observed = summary["synthetic_expectation_alignment"]["observed_risk_counts"]
    x = np.arange(len(categories))
    width = 0.36
    figure, axis = plt.subplots(figsize=(8, 4.5))
    axis.bar(x - width / 2, [expected.get(key, 0) for key in categories], width, label="Authored expectation")
    axis.bar(x + width / 2, [observed.get(key, 0) for key in categories], width, label="Observed development output")
    axis.set_xticks(x, categories, rotation=15)
    axis.set_ylabel("Scenario count")
    axis.set_title("Development-only synthetic expectation alignment")
    axis.legend()
    figure.tight_layout()
    figure.savefig(figure_root / "phase4_development_risk_distribution.png", dpi=150)
    plt.close(figure)
    figure.savefig(figure_root / "phase4_development_risk_distribution.pdf")

    ablation = summary["development_ablation"]["results"]
    keys = ["ml_only", "rules_only", "hybrid_without_url", "complete_hybrid"]
    labels = ["ML-only", "Rules-only", "Hybrid no URL", "Complete hybrid"]
    agreement = [ablation[key]["agreement_rate"] for key in keys]
    figure, axis = plt.subplots(figsize=(8, 4.5))
    axis.bar(labels, agreement)
    axis.set_ylim(0, 1)
    axis.set_ylabel("Exact development risk-category agreement")
    axis.set_title("Development-only risk ablation")
    figure.tight_layout()
    figure.savefig(figure_root / "phase4_development_ablation.png", dpi=150)
    figure.savefig(figure_root / "phase4_development_ablation.pdf")
    plt.close(figure)

    component = summary["in_process_performance"]["component_median_ms"]
    figure, axis = plt.subplots(figsize=(8, 4.5))
    axis.bar(
        list(component),
        list(component.values()),
    )
    axis.set_ylabel("Median in-process milliseconds")
    axis.set_title("Phase 4 component latency")
    figure.tight_layout()
    figure.savefig(figure_root / "phase4_component_latency.png", dpi=150)
    figure.savefig(figure_root / "phase4_component_latency.pdf")
    plt.close(figure)

    validation = f"""# Phase 4 Validation Evidence

## Scope and data integrity

- Evaluated only {summary['partition']['development_count']} development scenarios. No held-out message text or expected outcome was accessed by the evaluator.
- Held-out partition: {summary['partition']['heldout_count']} records in {summary['partition']['heldout_template_family_count']} template families; metadata SHA-256 `{summary['partition']['heldout_metadata_sha256']}`. The metadata digest covers scenario IDs and template-family identifiers only.
- Full source scenario file SHA-256: `{summary['checksums']['synthetic_dataset_sha256']}`.
- Development and held-out IDs and template families are disjoint.
- Phase 3 model SHA-256: `{summary['checksums']['model_sha256']}`. No model training or TF-IDF fitting occurred.
- The Phase 3 selected pipeline, dataset, and 0.5 threshold were not modified.

## Development-only findings

- Author-written expected risk outcomes: `{summary['synthetic_expectation_alignment']['expected_risk_counts']}`; observed outcomes: `{summary['synthetic_expectation_alignment']['observed_risk_counts']}`.
- Exact risk-category agreement among non-abstained development cases: {summary['synthetic_expectation_alignment']['exact_risk_agreement_non_abstained']}/{summary['synthetic_expectation_alignment']['non_abstained_count']}; coverage {summary['synthetic_expectation_alignment']['coverage']:.3f}; abstentions {summary['synthetic_expectation_alignment']['abstained_count']}.
- False escalation, specificity and benign false-positive behavior are unavailable: the development partition has no authored low-risk cases. These are synthetic expectation-alignment checks, not fraud-performance metrics.
- Mapped authored indicator-tag coverage: {summary['authored_indicator_tag_coverage']['detected_mapped_tag_occurrences']}/{summary['authored_indicator_tag_coverage']['mapped_tag_occurrences']} ({summary['authored_indicator_tag_coverage']['coverage']:.3f}).
- Mapped protective-action coverage: {summary['authored_recommendation_coverage']['covered_action_occurrences']}/{summary['authored_recommendation_coverage']['expected_action_occurrences']} ({summary['authored_recommendation_coverage']['coverage']:.3f}). This does not establish human-reviewed advice quality.

## Static URL and privacy boundary

- URL parsing is offline and returns structural counts/flags only; URLs are not visited, resolved or retained in evidence.
- The SMS classifier receives the Phase 3 training-equivalent redacted message. Model feature contributions describe spam log-odds and are not financial-risk explanations.
- Analysis outputs contain no submitted message or raw URL; aggregate evidence contains scenario identifiers and authored labels only.

## In-process timing boundary

- Warm in-process analysis P50/P95/P99: {summary['in_process_performance']['latency_p50_ms']:.3f}/{summary['in_process_performance']['latency_p95_ms']:.3f}/{summary['in_process_performance']['latency_p99_ms']:.3f} ms over {summary['in_process_performance']['analysis_count']} development analyses.
- Model/service load: {summary['in_process_performance']['model_service_load_ms']:.3f} ms. Timing excludes API, database, client/network, and concurrency. It is not evidence for the provisional 10-client workload target.
- Hardware/software details and RSS snapshots are in `reports/phase4/phase4_development_summary.json`.

## Limitations and gate

- The risk points and thresholds are provisional engineering policy, not calibrated fraud probabilities; synthetic expectations are unreviewed and are not ground truth.
- Contemporary financial-fraud labels, human advice review, privacy review, academic approval, and benign-development coverage remain unresolved.
- The held-out 40-scenario partition has not been evaluated. No Phase 5 API, database, frontend, or endpoint implementation has started.
"""
    (ROOT / "reports" / "evidence" / "phase4_validation.md").write_text(
        validation, encoding="utf-8"
    )


def main() -> None:
    result = run_evaluation()
    _write_outputs(result)
    print(
        json.dumps(
            {
                "development_count": result["summary"]["partition"][
                    "development_count"
                ],
                "heldout_count": result["summary"]["partition"]["heldout_count"],
                "heldout_content_accessed": result["summary"]["partition"][
                    "heldout_content_accessed"
                ],
                "heldout_metadata_sha256": result["summary"]["partition"][
                    "heldout_metadata_sha256"
                ],
                "synthetic_dataset_sha256": result["summary"]["checksums"][
                    "synthetic_dataset_sha256"
                ],
                "evidence": "reports/evidence/phase4_validation.md",
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
