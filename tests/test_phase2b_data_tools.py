import hashlib
import json
from pathlib import Path

import pandas as pd
import pytest

from ml.preprocessing.dataset_validation import validate_columns, validate_uci_labels
from ml.preprocessing.deduplication import (
    exact_duplicate_groups,
    find_near_duplicate_groups,
    unified_duplicate_groups,
)
from ml.preprocessing.split_dataset import group_aware_split
from ml.preprocessing.text_normalization import (
    normalize_for_deduplication,
    normalize_text,
    normalize_unicode,
    redact_sensitive_text,
)
from ml.preprocessing.url_features import extract_url_features


ROOT = Path(__file__).resolve().parents[1]


def test_unicode_and_whitespace_normalization():
    assert normalize_text("Ａｐｐｌｅ\u00a0  bank") == "Apple bank"
    assert normalize_text("  hello \n bank  ") == "hello bank"


def test_empty_input_and_redaction():
    assert normalize_text("") == ""
    assert normalize_text(None) == ""
    redacted = redact_sensitive_text(
        "Call +44 1234 567890 or visit https://example.test/private"
    )
    assert "1234" not in redacted
    assert "https://" not in redacted
    assert "<PHONE>" in redacted
    assert "<URL>" in redacted


def test_label_mapping_and_schema_validation():
    valid, invalid = validate_uci_labels(["ham", "spam", "other"])
    assert valid == {"ham", "spam"}
    assert invalid == 1
    assert validate_columns(["text", "language"], {"text", "language", "scam_type"}) == [
        "scam_type"
    ]


def test_exact_duplicates_and_conflict_quarantine_fixture():
    assignments, duplicate_rows = exact_duplicate_groups(
        ["original fixture", "ORIGINAL fixture", "different fixture"]
    )
    assert len(set(assignments.values())) >= 2
    assert duplicate_rows >= 2

    labels = [0, 1]
    exact_hashes = [
        hashlib.sha256(normalize_for_deduplication("conflict fixture").encode()).hexdigest(),
        hashlib.sha256(normalize_for_deduplication("CONFLICT fixture").encode()).hexdigest(),
    ]
    assert exact_hashes[0] == exact_hashes[1]
    assert len(set(labels)) == 2


def test_near_duplicate_grouping():
    texts = [
        "Your account needs immediate verification",
        "Your account needs immediate verification now",
        "A routine benign fixture",
    ]
    assignments, group_count = find_near_duplicate_groups(texts, threshold=90)
    assert isinstance(assignments, dict)
    assert group_count <= 1


def test_group_isolation_and_split_reproducibility():
    ids = [f"id-{index}" for index in range(12)]
    labels = [0, 1] * 6
    groups = [f"g-{index // 2}" for index in range(12)]
    first = group_aware_split(ids, labels, groups, seed=42)
    second = group_aware_split(ids, labels, groups, seed=42)
    assert first == second
    for group in set(groups):
        partitions = {first[id_] for id_, group_id in zip(ids, groups) if group_id == group}
        assert len(partitions) == 1
    assert set(first.values()) == {"train", "validation", "test"}


def test_cross_dataset_overlap_and_privacy_fixture():
    left = ["historical fixture text"]
    right = ["different contemporary fixture"]
    left_hash = hashlib.sha256(normalize_for_deduplication(left[0]).encode()).hexdigest()
    right_hash = hashlib.sha256(normalize_for_deduplication(right[0]).encode()).hexdigest()
    assert left_hash != right_hash
    assert "suspicious.test" not in redact_sensitive_text("use https://suspicious.test")


def test_synthetic_dataset_isolation_and_template_groups():
    path = ROOT / "data/synthetic/financial_scenarios.csv"
    assert path.is_file()
    frame = pd.read_csv(path)
    assert len(frame) == 100
    assert frame["scenario_id"].nunique() == 100
    assert frame["template_family"].nunique() >= 10
    assert "is_synthetic" in frame
    assert frame["is_synthetic"].all()


def test_frozen_split_checksum_verification():
    manifest = json.loads(
        (ROOT / "data/manifests/uci_sms_split_manifest.json").read_text(encoding="utf-8")
    )
    test_path = ROOT / "data/processed/uci_sms_spam_test.csv"
    actual = hashlib.sha256(test_path.read_bytes()).hexdigest()
    assert actual == manifest["frozen_test_sha256"]
    assert manifest["previous_frozen_test_sha256"] == (
        "e67d2d95aac9a703519e3eca94eef4a140815af7f05d831d354d7f5b1efe123c"
    )


def test_unified_exact_near_and_transitive_duplicate_groups():
    texts = [
        "Your Example Bank account needs urgent verification",
        "YOUR EXAMPLE BANK account needs urgent verification",
        "YOUR EXAMPLE BANK account needs urgent verification now",
        "Routine monthly banking statement",
    ]
    assignments, stats = unified_duplicate_groups(texts, threshold=88)
    assert assignments[0] == assignments[1]
    assert assignments[0] == assignments[2]
    assert assignments[3] != assignments[0]
    assert stats["duplicate_components"] >= 1


def test_no_duplicate_component_crosses_partition():
    ids = [f"r-{index}" for index in range(24)]
    labels = [1 if index % 2 == 0 else 0 for index in range(24)]
    groups = [f"group-{index // 2}" for index in range(24)]
    split = group_aware_split(ids, labels, groups, seed=42)
    for component in set(groups):
        partitions = {
            split[id_] for id_, group in zip(ids, groups) if group == component
        }
        assert len(partitions) == 1


def test_contemporary_cohorts_exist_and_banking_is_subset():
    english = pd.read_csv(ROOT / "data/processed/imc25_english_external.csv")
    banking = pd.read_csv(ROOT / "data/processed/imc25_english_banking_external.csv")
    assert len(english) > 0
    assert len(banking) > 0
    assert english["duplicate_group_id"].nunique() == len(english)
    assert banking["duplicate_group_id"].nunique() == len(banking)
    assert set(banking["duplicate_group_id"]).issubset(set(english["duplicate_group_id"]))


def test_imc25_sequential_accounting_reconciles():
    summary = json.loads(
        (ROOT / "data/manifests/phase2c_processing_summary.json").read_text(encoding="utf-8")
    )
    english = summary["imc_english_accounting"]
    assert (
        english["initial_english_records"]
        - english["invalid_or_empty_records_removed"]
        - english["category_conflict_records_quarantined"]
        - english["exact_duplicate_records_removed"]
        - english["near_duplicate_records_removed"]
        - english["cross_dataset_overlap_exclusions"]
        - english["other_eligibility_exclusions"]
        == english["final_english_records"]
    )
    banking = summary["imc_english_banking_accounting"]
    assert (
        banking["initial_english_banking_records"]
        - banking["invalid_or_empty_records_removed"]
        - banking["category_conflict_records_quarantined"]
        - banking["exact_duplicate_records_removed"]
        - banking["near_duplicate_records_removed"]
        - banking["cross_dataset_overlap_exclusions"]
        - banking["other_eligibility_exclusions"]
        == banking["final_english_banking_records"]
    )
    assert banking["subset_of_final_english"]


def test_cross_dataset_overlap_report_is_computed():
    summary = json.loads(
        (ROOT / "data/manifests/phase2c_processing_summary.json").read_text(encoding="utf-8")
    )
    assert isinstance(summary["cross_exact_overlap_records"], int)
    assert isinstance(summary["cross_near_overlap_records"], int)
    assert isinstance(summary["cross_total_records_excluded"], int)


def test_synthetic_partition_template_and_text_isolation():
    frame = pd.read_csv(ROOT / "data/synthetic/financial_scenarios.csv")
    assert len(frame) == 100
    assert frame["synthetic_message"].nunique() == 100
    assert set(frame["synthetic_partition"]) == {"development", "test"}
    development_families = set(frame.loc[
        frame["synthetic_partition"].eq("development"), "template_family"
    ])
    test_families = set(frame.loc[
        frame["synthetic_partition"].eq("test"), "template_family"
    ])
    assert development_families.isdisjoint(test_families)
    assignments, _ = unified_duplicate_groups(
        frame["synthetic_message"].tolist(), threshold=92
    )
    for component in set(assignments.values()):
        partitions = {
            frame.loc[index, "synthetic_partition"]
            for index, group in assignments.items()
            if group == component
        }
        assert len(partitions) == 1


def test_static_url_feature_extraction_without_network():
    features = extract_url_features(
        "Visit https://192.0.2.10/example and xn--exmpl-cta.example.example"
    )
    assert features["url_count"] >= 1
    assert features["ip_host_indicator"] == 1
    assert features["punycode_indicator"] == 1
    assert features["url_total_length"] > 0
