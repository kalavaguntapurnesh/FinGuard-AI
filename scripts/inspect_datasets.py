"""Inspect approved local datasets without displaying record text or URLs."""

from __future__ import annotations

import csv
import hashlib
import re
import unicodedata
from collections import Counter
from pathlib import Path
from typing import Iterable

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "reports/tables"
TEXT_COLUMNS = {"message", "message_text", "text", "sms", "sms_text", "body", "content"}
LABEL_COLUMNS = {
    "label",
    "class",
    "spam",
    "target",
    "scam_label",
    "is_smishing",
    "category",
    "scam_type",
}
DATE_COLUMNS = {"date", "timestamp", "time", "reported_at", "created_at", "message_date"}
GROUP_COLUMNS = {"campaign_id", "campaign", "group_id"}
URL_PATTERN = re.compile(r"(?i)\b(?:https?://|www\.)[^\s<>]+")
SPACE_PATTERN = re.compile(r"\s+")
SAFE_LABELS = {
    "label": {"ham", "spam", "phishing", "smishing", "fraud", "not_fraud", "legitimate", "scam", "unknown", "other"},
    "class": {"ham", "spam", "phishing", "smishing", "fraud", "not_fraud", "legitimate", "scam", "unknown", "other"},
    "spam": {"ham", "spam"},
    "scam_label": {"fraud", "not_fraud", "legitimate", "scam", "unknown", "other"},
    "is_smishing": {"true", "false", "yes", "no", "1", "0"},
    "category": {"ham", "spam", "phishing", "smishing", "fraud", "not_fraud", "legitimate", "scam", "unknown", "other"},
    "scam_type": {"banking", "others", "delivery", "government", "telecom", "spam", "wrong number", "hey mum/dad"},
    "day_of_week": {"monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"},
}


def normalize_text(value: str) -> str:
    return SPACE_PATTERN.sub(" ", unicodedata.normalize("NFKC", value).casefold()).strip()


def text_hashes(texts: Iterable[str]) -> set[str]:
    hashes: set[str] = set()
    for text in texts:
        normalized = normalize_text(text)
        if normalized:
            hashes.add(hashlib.sha256(normalized.encode("utf-8")).hexdigest())
    return hashes


def safe_label_distribution(series: pd.Series, column_name: str) -> str:
    allowed = SAFE_LABELS.get(column_name.strip().casefold())
    if not allowed:
        return "values_suppressed"
    counts = series.astype(str).value_counts(dropna=False)
    safe_counts: Counter[str] = Counter()
    for raw_value, count in counts.items():
        normalized = str(raw_value).strip().casefold()
        key = normalized if normalized in allowed else "other_or_redacted"
        safe_counts[key] += int(count)
    return ";".join(f"{key}={count}" for key, count in sorted(safe_counts.items()))


def parse_uci_records(lines: Iterable[str]) -> list[tuple[str, str]]:
    records: list[tuple[str, str]] = []
    for line in lines:
        row = line.rstrip("\r\n")
        if "\t" not in row:
            raise ValueError("UCI source contains a row without the expected label/text separator.")
        label, message = row.split("\t", 1)
        records.append((label.strip(), message))
    return records


def read_csv_safe(
    path: Path, header: int | None = 0, names: list[str] | None = None
) -> pd.DataFrame:
    for encoding in ("utf-8-sig", "cp1252"):
        try:
            return pd.read_csv(
                path,
                dtype="string",
                keep_default_na=False,
                encoding=encoding,
                on_bad_lines="error",
                header=header,
                names=names,
            )
        except UnicodeDecodeError:
            continue
    raise UnicodeError("Dataset encoding is not supported by the inspection script.")


def select_column(columns: Iterable[str], candidates: set[str]) -> str | None:
    normalized = {str(column).strip().casefold(): str(column) for column in columns}
    for candidate in candidates:
        if candidate in normalized:
            return normalized[candidate]
    return None


def summarize_csv(
    dataset_id: str,
    path: Path,
    header: int | None = 0,
    names: list[str] | None = None,
) -> tuple[dict[str, object], dict[str, object], set[str]]:
    frame = read_csv_safe(path, header=header, names=names)
    columns = list(frame.columns)
    text_column = select_column(columns, TEXT_COLUMNS)
    label_column = select_column(columns, LABEL_COLUMNS)
    categorical_column = label_column or select_column(columns, {"day_of_week"})
    group_column = select_column(columns, GROUP_COLUMNS)
    date_column = select_column(columns, DATE_COLUMNS)

    file_hash = hashlib.sha256(path.read_bytes()).hexdigest()
    inventory = {
        "dataset_id": dataset_id,
        "file": str(path.relative_to(ROOT)),
        "status": "inspected",
        "bytes": path.stat().st_size,
        "sha256": file_hash,
        "rows": len(frame),
        "columns": len(columns),
        "column_names": "|".join(str(column) for column in columns),
    }

    missing_by_column = {
        str(column): int((frame[column].astype("string").fillna("").str.strip() == "").sum())
        for column in columns
    }
    stats: dict[str, object] = {
        "dataset_id": dataset_id,
        "file": str(path.relative_to(ROOT)),
        "rows": len(frame),
        "columns": len(columns),
        "missing_cells": sum(missing_by_column.values()),
        "missing_by_column": ";".join(
            f"{column}={count}" for column, count in missing_by_column.items()
        ),
        "categorical_field": categorical_column or "not_identified",
        "categorical_distribution": "",
        "text_column": text_column or "not_identified",
        "exact_duplicate_text_rows": "",
        "distinct_text_hashes": "",
        "rows_with_static_url_pattern": "",
        "group_column": group_column or "not_identified",
        "unique_groups": "",
        "date_column": date_column or "not_identified",
        "date_min_utc": "",
        "date_max_utc": "",
    }

    if categorical_column:
        stats["categorical_distribution"] = safe_label_distribution(
            frame[categorical_column], categorical_column
        )

    hashes: set[str] = set()
    if text_column:
        texts = frame[text_column].astype(str).tolist()
        hashes = text_hashes(texts)
        stats["distinct_text_hashes"] = len(hashes)
        normalized_nonempty = [normalize_text(text) for text in texts if normalize_text(text)]
        stats["exact_duplicate_text_rows"] = len(normalized_nonempty) - len(set(normalized_nonempty))
        stats["rows_with_static_url_pattern"] = sum(
            bool(URL_PATTERN.search(text)) for text in texts
        )

    if group_column:
        groups = frame[group_column].astype(str).str.strip()
        groups = groups[groups != ""]
        stats["unique_groups"] = int(groups.nunique())

    if date_column:
        raw_dates = frame[date_column].astype(str).str.strip()
        numeric_dates = pd.to_numeric(raw_dates, errors="coerce")
        valid_numeric = numeric_dates.dropna()
        median = float(valid_numeric.median()) if len(valid_numeric) else 0
        if (
            len(valid_numeric) >= max(1, int(len(raw_dates) * 0.8))
            and median >= 1_000_000_000
        ):
            unit = "ms" if median > 10_000_000_000 else "s"
            dates = pd.to_datetime(numeric_dates, unit=unit, errors="coerce", utc=True)
        else:
            has_explicit_date = raw_dates.str.match(
                r"^\s*(?:\d{4}[-/]\d{1,2}[-/]\d{1,2}|\d{1,2}[-/]\d{1,2}[-/]\d{2,4})"
            )
            if int(has_explicit_date.sum()) < max(1, int(len(raw_dates) * 0.8)):
                dates = pd.Series(pd.NaT, index=raw_dates.index, dtype="datetime64[ns, UTC]")
            else:
                dates = pd.to_datetime(raw_dates, errors="coerce", utc=True)
        valid_dates = dates.dropna()
        if len(valid_dates):
            stats["date_min_utc"] = valid_dates.min().isoformat()
            stats["date_max_utc"] = valid_dates.max().isoformat()

    return inventory, stats, hashes


def summarize_uci(path: Path) -> tuple[dict[str, object], dict[str, object], set[str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as source:
        records = parse_uci_records(source)

    messages = [message for _, message in records]
    hashes = text_hashes(messages)
    inventory = {
        "dataset_id": "uci_sms_spam_collection",
        "file": str(path.relative_to(ROOT)),
        "status": "inspected",
        "bytes": path.stat().st_size,
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "rows": len(records),
        "columns": 2,
        "column_names": "source_label|message_text",
    }
    stats = {
        "dataset_id": "uci_sms_spam_collection",
        "file": str(path.relative_to(ROOT)),
        "rows": len(records),
        "columns": 2,
        "missing_cells": 0,
        "missing_by_column": "not_applicable; parsed tab-separated source",
        "categorical_field": "source_label",
        "categorical_distribution": safe_label_distribution(
            pd.Series([label for label, _ in records]), "label"
        ),
        "text_column": "message_text",
        "exact_duplicate_text_rows": len(messages) - len(hashes),
        "distinct_text_hashes": len(hashes),
        "rows_with_static_url_pattern": sum(bool(URL_PATTERN.search(text)) for text in messages),
        "group_column": "not_available",
        "unique_groups": "",
        "date_column": "not_available",
        "date_min_utc": "",
        "date_max_utc": "",
    }
    return inventory, stats, hashes


def write_csv(path: Path, rows: list[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        raise ValueError("No inspection results to write.")
    with path.open("w", newline="", encoding="utf-8") as output:
        writer = csv.DictWriter(output, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    inventories: list[dict[str, object]] = []
    statistics: list[dict[str, object]] = []
    dataset_hashes: dict[str, set[str]] = {}

    uci_file = ROOT / "data/raw/uci_sms_spam/SMSSpamCollection"
    if uci_file.exists():
        inventory, stats, hashes = summarize_uci(uci_file)
        inventories.append(inventory)
        statistics.append(stats)
        dataset_hashes["uci_sms_spam_collection"] = hashes
    else:
        inventories.append(
            {
                "dataset_id": "uci_sms_spam_collection",
                "file": "data/raw/uci_sms_spam/SMSSpamCollection",
                "status": "not_acquired",
                "bytes": "",
                "sha256": "",
                "rows": "",
                "columns": "",
                "column_names": "",
            }
        )

    for dataset_id, relative_path in (
        ("smishing_dataset_imc25", "data/raw/smishing_imc25/final_dataset_output.csv"),
        ("smishing_dataset_imc25", "data/raw/smishing_imc25/time_day.csv"),
    ):
        path = ROOT / relative_path
        if not path.exists():
            inventories.append(
                {
                    "dataset_id": dataset_id,
                    "file": relative_path,
                    "status": "not_acquired",
                    "bytes": "",
                    "sha256": "",
                    "rows": "",
                    "columns": "",
                    "column_names": "",
                }
            )
            continue
        if path.name == "time_day.csv":
            inventory, stats, hashes = summarize_csv(
                dataset_id,
                path,
                header=None,
                names=["day_of_week", "time_of_day"],
            )
        else:
            inventory, stats, hashes = summarize_csv(dataset_id, path)
        inventories.append(inventory)
        statistics.append(stats)
        if hashes:
            dataset_hashes.setdefault(dataset_id, set()).update(hashes)

    inventories.append(
        {
            "dataset_id": "sms_phishing_dataset_2024",
            "file": "not downloaded",
            "status": "deferred_pending_rights_and_privacy_review",
            "bytes": "",
            "sha256": "",
            "rows": "",
            "columns": "",
            "column_names": "",
        }
    )

    overlaps: list[dict[str, object]] = []
    available = list(dataset_hashes.items())
    for index, (left_id, left_hashes) in enumerate(available):
        for right_id, right_hashes in available[index + 1 :]:
            overlaps.append(
                {
                    "dataset_a": left_id,
                    "dataset_b": right_id,
                    "exact_normalized_message_hash_overlap": len(left_hashes & right_hashes),
                    "method": "NFKC, casefold, whitespace collapse, SHA-256; no record text emitted",
                }
            )

    write_csv(OUTPUT / "dataset_inventory.csv", inventories)
    write_csv(OUTPUT / "initial_dataset_statistics.csv", statistics)
    if overlaps:
        write_csv(OUTPUT / "exact_overlap_summary.csv", overlaps)
    print(
        "Inspection complete: "
        f"{len(inventories)} inventory entries, {len(statistics)} statistics rows; "
        "record text and URLs were not emitted."
    )


if __name__ == "__main__":
    main()
