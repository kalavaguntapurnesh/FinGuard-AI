import csv

from scripts.evaluate_phase4_development import load_development_scenarios


def test_partition_loader_keeps_heldout_content_out_of_evaluation_records(tmp_path):
    path = tmp_path / "scenarios.csv"
    fieldnames = [
        "scenario_id",
        "scenario_category",
        "template_family",
        "synthetic_partition",
        "synthetic_message",
        "expected_indicators",
        "expected_protective_behaviour",
        "expected_risk_behaviour",
    ]
    rows = [
        {
            "scenario_id": "DEV-1",
            "scenario_category": "test",
            "template_family": "dev-family",
            "synthetic_partition": "development",
            "synthetic_message": "development-only message",
            "expected_indicators": "urgency",
            "expected_protective_behaviour": "verify independently",
            "expected_risk_behaviour": "medium",
        },
        {
            "scenario_id": "HOLDOUT-1",
            "scenario_category": "test",
            "template_family": "heldout-family",
            "synthetic_partition": "test",
            "synthetic_message": "held-out message must not be evaluated",
            "expected_indicators": "held-out label",
            "expected_protective_behaviour": "held-out action",
            "expected_risk_behaviour": "held-out outcome",
        },
    ]
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    development, metadata = load_development_scenarios(path, expected_counts=(1, 1))

    assert len(development) == 1
    assert development[0]["scenario_id"] == "DEV-1"
    assert "held-out message" not in str(development)
    assert "held-out outcome" not in str(development)
    assert metadata["heldout_count"] == 1
    assert metadata["heldout_content_accessed"] is False
    assert metadata["partition_isolation_verified"] is True
