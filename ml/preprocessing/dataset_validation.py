"""Small validation helpers for source schemas and labels."""

from __future__ import annotations

from collections.abc import Iterable


UCI_REQUIRED = {"label", "text"}
IMC25_REQUIRED = {"text", "language", "scam_type"}


def validate_columns(columns: Iterable[str], required: set[str]) -> list[str]:
    actual = set(columns)
    missing = sorted(required - actual)
    return missing


def validate_uci_labels(labels: Iterable[object]) -> tuple[set[str], int]:
    allowed = {"ham", "spam"}
    valid: set[str] = set()
    invalid = 0
    for label in labels:
        value = str(label).strip().casefold()
        if value in allowed:
            valid.add(value)
        else:
            invalid += 1
    return valid, invalid
