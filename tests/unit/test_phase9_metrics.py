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


def test_exact_agreement_and_mismatches():
    result = exact_agreement(
        ["HIGH_RISK", "MEDIUM_RISK", "HIGH_RISK"],
        ["HIGH_RISK", "LOW_OBSERVED_RISK", "HIGH_RISK"],
    )
    assert result == {
        "matched": 2,
        "mismatched": 1,
        "denominator": 3,
        "agreement": 2 / 3,
    }


def test_confusion_matrix_missing_class_is_zero_not_fabricated():
    matrix = confusion_matrix(
        ["HIGH_RISK", "HIGH_RISK"],
        ["HIGH_RISK", "MEDIUM_RISK"],
    )
    assert matrix["LOW_OBSERVED_RISK"] == {
        "HIGH_RISK": 0,
        "MEDIUM_RISK": 0,
        "LOW_OBSERVED_RISK": 0,
        "INSUFFICIENT_EVIDENCE": 0,
    }
    metrics = per_class_metrics(matrix)
    assert metrics["LOW_OBSERVED_RISK"]["support"] == 0
    assert metrics["LOW_OBSERVED_RISK"]["precision"] is None
    assert metrics["LOW_OBSERVED_RISK"]["recall"] is None


def test_under_and_over_escalation_are_separate():
    under = under_escalation(
        ["HIGH_RISK", "HIGH_RISK", "HIGH_RISK"],
        ["MEDIUM_RISK", "LOW_OBSERVED_RISK", "INSUFFICIENT_EVIDENCE"],
    )
    assert under["total_under_escalation"] == 3
    assert under["high_to_medium"] == 1
    assert under["high_to_low"] == 1
    assert under["high_to_insufficient"] == 1
    over = over_escalation(
        ["LOW_OBSERVED_RISK", "LOW_OBSERVED_RISK"],
        ["HIGH_RISK", "LOW_OBSERVED_RISK"],
    )
    assert over["low_to_high"] == 1
    assert over["rate"] == 0.5


def test_abstention_and_coverage():
    abstention = abstention_summary(
        ["HIGH_RISK", "INSUFFICIENT_EVIDENCE", "LOW_OBSERVED_RISK"]
    )
    assert abstention["count"] == 1
    assert abstention["coverage"] == 2 / 3
    coverage_result = coverage(
        [["A", "B"], ["C"]],
        [["A"], ["C", "D"]],
    )
    assert coverage_result["matched_occurrences"] == 2
    assert coverage_result["expected_occurrences"] == 3
    assert coverage_result["coverage"] == 2 / 3
    assert coverage_result["missing"] == ["D"]
    assert coverage_result["additional"] == ["B"]


def test_wilson_interval_and_zero_denominator():
    interval = wilson_interval(20, 40)
    assert interval is not None
    assert 0.34 < interval[0] < 0.40
    assert 0.60 < interval[1] < 0.66
    assert wilson_interval(0, 0) is None
