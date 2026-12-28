"""Focused Phase 9 synthetic-evaluation metric functions."""

from __future__ import annotations

from math import sqrt
from typing import Iterable, Sequence


RISK_LEVELS = (
    "HIGH_RISK",
    "MEDIUM_RISK",
    "LOW_OBSERVED_RISK",
    "INSUFFICIENT_EVIDENCE",
)


def confusion_matrix(
    expected: Sequence[str],
    observed: Sequence[str],
    levels: Sequence[str] = RISK_LEVELS,
) -> dict[str, dict[str, int]]:
    if len(expected) != len(observed):
        raise ValueError("Expected and observed values must have equal lengths.")
    matrix = {row: {column: 0 for column in levels} for row in levels}
    for expected_level, observed_level in zip(expected, observed):
        if expected_level not in matrix:
            raise ValueError(f"Unknown expected level: {expected_level}")
        if observed_level not in matrix[expected_level]:
            raise ValueError(f"Unknown observed level: {observed_level}")
        matrix[expected_level][observed_level] += 1
    return matrix


def exact_agreement(expected: Sequence[str], observed: Sequence[str]) -> dict:
    if len(expected) != len(observed):
        raise ValueError("Expected and observed values must have equal lengths.")
    matched = sum(a == b for a, b in zip(expected, observed))
    denominator = len(expected)
    return {
        "matched": matched,
        "mismatched": denominator - matched,
        "denominator": denominator,
        "agreement": matched / denominator if denominator else None,
    }


def per_class_metrics(
    matrix: dict[str, dict[str, int]],
    levels: Sequence[str] = RISK_LEVELS,
) -> dict[str, dict[str, float | None]]:
    metrics: dict[str, dict[str, float | None]] = {}
    for level in levels:
        tp = matrix[level][level]
        actual = sum(matrix[level].values())
        predicted = sum(matrix[row][level] for row in levels)
        precision = tp / predicted if predicted else None
        recall = tp / actual if actual else None
        f1 = (
            2 * precision * recall / (precision + recall)
            if precision is not None
            and recall is not None
            and (precision + recall) > 0
            else None
        )
        metrics[level] = {
            "precision": precision,
            "recall": recall,
            "f1": f1,
            "support": actual,
            "predicted": predicted,
        }
    return metrics


def wilson_interval(successes: int, trials: int, z: float = 1.96) -> tuple[float, float] | None:
    if trials <= 0:
        return None
    if successes < 0 or successes > trials:
        raise ValueError("Successes must be between zero and trials.")
    proportion = successes / trials
    denominator = 1 + z * z / trials
    centre = (proportion + z * z / (2 * trials)) / denominator
    margin = z * sqrt(
        proportion * (1 - proportion) / trials + z * z / (4 * trials * trials)
    ) / denominator
    return (max(0.0, centre - margin), min(1.0, centre + margin))


def under_escalation(expected: Sequence[str], observed: Sequence[str]) -> dict:
    high_expected = sum(level == "HIGH_RISK" for level in expected)
    high_to_medium = sum(
        a == "HIGH_RISK" and b == "MEDIUM_RISK"
        for a, b in zip(expected, observed)
    )
    high_to_low = sum(
        a == "HIGH_RISK" and b == "LOW_OBSERVED_RISK"
        for a, b in zip(expected, observed)
    )
    high_to_abstain = sum(
        a == "HIGH_RISK" and b == "INSUFFICIENT_EVIDENCE"
        for a, b in zip(expected, observed)
    )
    total = high_to_medium + high_to_low + high_to_abstain
    return {
        "high_expected": high_expected,
        "total_under_escalation": total,
        "high_to_medium": high_to_medium,
        "high_to_low": high_to_low,
        "high_to_insufficient": high_to_abstain,
        "rate": total / high_expected if high_expected else None,
    }


def over_escalation(expected: Sequence[str], observed: Sequence[str]) -> dict:
    low_expected = sum(level == "LOW_OBSERVED_RISK" for level in expected)
    low_to_high = sum(
        a == "LOW_OBSERVED_RISK" and b == "HIGH_RISK"
        for a, b in zip(expected, observed)
    )
    return {
        "low_expected": low_expected,
        "low_to_high": low_to_high,
        "rate": low_to_high / low_expected if low_expected else None,
    }


def abstention_summary(observed: Iterable[str]) -> dict:
    observations = list(observed)
    count = sum(level == "INSUFFICIENT_EVIDENCE" for level in observations)
    coverage = (len(observations) - count) / len(observations) if observations else None
    return {
        "count": count,
        "denominator": len(observations),
        "rate": count / len(observations) if observations else None,
        "coverage": coverage,
    }


def coverage(observed_ids: Iterable[Iterable[str]], expected_ids: Iterable[Iterable[str]]) -> dict:
    observed_lists = list(observed_ids)
    expected_lists = list(expected_ids)
    if len(observed_lists) != len(expected_lists):
        raise ValueError("Observed and expected coverage lists must align.")
    expected_total = 0
    matched_total = 0
    missing = []
    additional = []
    for index, (observed, expected) in enumerate(zip(observed_lists, expected_lists)):
        observed_set = set(observed)
        expected_set = set(expected)
        expected_total += len(expected_set)
        matched_total += len(observed_set & expected_set)
        missing.extend(sorted(expected_set - observed_set))
        additional.extend(sorted(observed_set - expected_set))
    return {
        "expected_occurrences": expected_total,
        "matched_occurrences": matched_total,
        "coverage": matched_total / expected_total if expected_total else None,
        "missing": sorted(set(missing)),
        "additional": sorted(set(additional)),
    }
