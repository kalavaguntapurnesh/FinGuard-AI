"""Generate privacy-safe aggregate EDA for prepared Phase 2B datasets."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ml.preprocessing.text_normalization import normalize_text

PROCESSED = ROOT / "data/processed"
RAW_IMC = ROOT / "data/raw/smishing_imc25/final_dataset_output.csv"
FIGURES = ROOT / "reports/figures"
TABLES = ROOT / "reports/tables"

sns.set_theme(style="whitegrid")


def save_figure(name: str) -> None:
    FIGURES.mkdir(parents=True, exist_ok=True)
    fig = plt.gcf()
    fig.tight_layout()
    fig.savefig(FIGURES / f"{name}.png", dpi=180, bbox_inches="tight")
    fig.savefig(FIGURES / f"{name}.pdf", bbox_inches="tight")
    plt.close(fig)


def save_table(name: str, frame: pd.DataFrame) -> None:
    TABLES.mkdir(parents=True, exist_ok=True)
    frame.to_csv(TABLES / f"{name}.csv", index=False)


def main() -> None:
    uci = pd.read_csv(PROCESSED / "uci_sms_spam_processed.csv")
    english = pd.read_csv(PROCESSED / "imc25_english_external.csv")
    banking = pd.read_csv(PROCESSED / "imc25_english_banking_external.csv")
    imc = pd.read_csv(RAW_IMC, dtype="string", keep_default_na=False)
    synthetic = pd.read_csv(ROOT / "data/synthetic/financial_scenarios.csv")
    summary = json.loads(
        (ROOT / "data/manifests/phase2c_processing_summary.json").read_text(encoding="utf-8")
    )

    for name, counts in (
        ("uci_original_class_distribution", uci["source_label"].value_counts()),
        ("uci_cleaned_class_distribution", uci["source_label"].value_counts()),
    ):
        counts = counts.sort_index()
        plt.figure(figsize=(7, 4.5))
        sns.barplot(x=counts.index, y=counts.values)
        plt.title(name.replace("_", " ").title())
        plt.ylabel("Record count")
        plt.xlabel("Source label")
        save_figure(name)
        save_table(name, counts.rename("count").rename_axis("label").reset_index())

    scam_counts = imc["scam_type"].replace("", "missing_or_unrecognized").value_counts()
    plt.figure(figsize=(9, 5))
    sns.barplot(x=scam_counts.index, y=scam_counts.values)
    plt.xticks(rotation=35, ha="right")
    plt.title("IMC25 Scam Category Distribution")
    plt.ylabel("Record count")
    save_figure("imc25_scam_category_distribution")
    save_table(
        "imc25_scam_category_distribution",
        scam_counts.rename("count").rename_axis("scam_type").reset_index(),
    )

    language_counts = imc["language"].replace("", "missing_or_unrecognized").value_counts()
    plt.figure(figsize=(12, 5))
    sns.barplot(x=language_counts.index, y=language_counts.values)
    plt.xticks(rotation=60, ha="right")
    plt.title("IMC25 Source Language Distribution")
    plt.ylabel("Record count")
    save_figure("imc25_language_distribution")
    save_table(
        "imc25_language_distribution",
        language_counts.rename("count").rename_axis("language").reset_index(),
    )

    banking_counts = banking["scam_type"].value_counts()
    plt.figure(figsize=(6, 4))
    sns.barplot(x=banking_counts.index, y=banking_counts.values)
    plt.title("English Banking-Category Cohort")
    plt.ylabel("Record count")
    save_figure("imc25_english_banking_cohort")
    save_table(
        "imc25_english_banking_cohort",
        banking_counts.rename("count").rename_axis("scam_type").reset_index(),
    )

    uci_lengths = uci["redacted_text"].fillna("").map(len)
    imc_lengths = english["redacted_text"].fillna("").map(len)
    plt.figure(figsize=(8, 5))
    sns.histplot(uci_lengths, bins=30, label="UCI", kde=False)
    sns.histplot(imc_lengths, bins=30, label="IMC25 English", kde=False)
    plt.legend()
    plt.title("Redacted Message Length Distribution")
    plt.xlabel("Character count")
    save_figure("message_length_distributions")
    save_table(
        "message_length_distributions",
        pd.DataFrame({
            "dataset": ["uci"] * len(uci_lengths) + ["imc25_english"] * len(imc_lengths),
            "redacted_character_count": list(uci_lengths) + list(imc_lengths),
        }),
    )

    duplicate_table = pd.DataFrame([
        {"dataset": "uci_sms", "statistic": "exact_duplicate_records_removed", "count": summary["uci_exact_duplicate_records_removed"]},
        {"dataset": "uci_sms", "statistic": "near_duplicate_groups", "count": summary["uci_near_duplicate_groups"]},
        {"dataset": "imc25_english", "statistic": "exact_duplicate_records_removed", "count": summary["imc_english_accounting"]["exact_duplicate_records_removed"]},
        {"dataset": "imc25_english", "statistic": "near_duplicate_records_removed", "count": summary["imc_english_accounting"]["near_duplicate_records_removed"]},
        {"dataset": "imc25_english", "statistic": "category_conflict_records_quarantined", "count": summary["imc_english_accounting"]["category_conflict_records_quarantined"]},
    ])
    plt.figure(figsize=(8, 4.5))
    sns.barplot(data=duplicate_table, x="statistic", y="count", hue="dataset")
    plt.xticks(rotation=25, ha="right")
    plt.title("Duplicate and Near-Duplicate Results")
    save_figure("duplicate_statistics")
    save_table("duplicate_statistics", duplicate_table)

    url_pattern = re.compile(r"(?i)<url>")
    url_table = pd.DataFrame([
        {"dataset": "uci_sms", "count": int(uci["redacted_text"].fillna("").str.contains(url_pattern).sum())},
        {"dataset": "imc25_english", "count": int(english["redacted_text"].fillna("").str.contains(url_pattern).sum())},
    ])
    plt.figure(figsize=(6, 4))
    sns.barplot(data=url_table, x="dataset", y="count")
    plt.title("Static URL-Placeholder Prevalence")
    save_figure("static_url_placeholder_prevalence")
    save_table("static_url_placeholder_prevalence", url_table)

    missing_table = pd.DataFrame([
        {"field": "text", "missing_count": int(imc["text"].fillna("").str.strip().eq("").sum())},
        {"field": "scam_type", "missing_count": int(imc["scam_type"].fillna("").str.strip().eq("").sum())},
    ])
    plt.figure(figsize=(6, 4))
    sns.barplot(data=missing_table, x="field", y="missing_count")
    plt.title("IMC25 Missing Metadata")
    save_figure("imc25_missing_metadata")
    save_table("imc25_missing_metadata", missing_table)

    split_table = pd.DataFrame([
        {"split": split, "label": label, "count": count}
        for split, labels in summary["split_class_distribution"].items()
        for label, count in labels.items()
    ])
    plt.figure(figsize=(8, 5))
    sns.barplot(data=split_table, x="split", y="count", hue="label")
    plt.title("Historical Train, Validation and Test Distributions")
    save_figure("historical_split_distributions")
    save_table("historical_split_distributions", split_table)

    exclusion_table = pd.DataFrame([
        {"stage": "uci_original", "count": summary["uci_original_count"]},
        {"stage": "uci_valid_after_quarantine", "count": summary["uci_valid_count"]},
        {"stage": "imc_original", "count": summary["imc_original_count"]},
        {"stage": "imc_english", "count": summary["imc_english_final_count"]},
        {"stage": "imc_english_banking", "count": summary["imc_english_banking_final_count"]},
    ])
    plt.figure(figsize=(9, 5))
    sns.barplot(data=exclusion_table, x="stage", y="count")
    plt.xticks(rotation=35, ha="right")
    plt.title("Dataset Processing and Exclusion Summary")
    save_figure("processing_exclusion_summary")
    save_table("processing_exclusion_summary", exclusion_table)

    scenario_counts = synthetic["scenario_category"].value_counts()
    plt.figure(figsize=(10, 5))
    sns.barplot(x=scenario_counts.index, y=scenario_counts.values)
    plt.xticks(rotation=35, ha="right")
    plt.title("Synthetic Scenario Coverage")
    plt.ylabel("Scenario count")
    save_figure("synthetic_scenario_coverage")
    save_table(
        "synthetic_scenario_coverage",
        scenario_counts.rename("count").rename_axis("scenario_category").reset_index(),
    )

    print(json.dumps({
        "figures_directory": str(FIGURES),
        "tables_directory": str(TABLES),
        "synthetic_scenarios": len(synthetic),
        "processed_rows": len(uci),
    }, indent=2))


if __name__ == "__main__":
    main()
