from pathlib import Path

import pandas as pd
import pytest

from scripts.download_datasets import AcquisitionError, safe_extract_uci, validate_url
from scripts.inspect_datasets import (
    normalize_text,
    parse_uci_records,
    safe_label_distribution,
    text_hashes,
)


def test_source_url_requires_reviewed_https_host() -> None:
    validate_url("https://archive.ics.uci.edu/static/public/228/sms+spam+collection.zip")

    with pytest.raises(AcquisitionError):
        validate_url("https://example.org/dataset.zip")

    with pytest.raises(AcquisitionError):
        validate_url("http://raw.githubusercontent.com/owner/repo/file.csv")

    with pytest.raises(AcquisitionError):
        validate_url("https://raw.githubusercontent.com:8443/owner/repo/file.csv")


def test_uci_extraction_rejects_path_traversal(tmp_path: Path) -> None:
    import zipfile

    archive_path = tmp_path / "unsafe.zip"
    with zipfile.ZipFile(archive_path, "w") as archive:
        archive.writestr("../outside.txt", "not data")
        archive.writestr("SMSSpamCollection", "ham\tmessage\n")

    with pytest.raises(AcquisitionError):
        safe_extract_uci(archive_path, tmp_path / "extract")


def test_text_hashing_normalizes_without_exposing_text() -> None:
    assert normalize_text(" A  Message ") == "a message"
    assert text_hashes(["A message", "a  MESSAGE"]) == text_hashes(["a message"])


def test_uci_parser_treats_each_physical_line_as_a_record() -> None:
    rows = parse_uci_records(['ham\tunbalanced " quote\n', "spam\tsecond record\n"])

    assert len(rows) == 2
    assert [label for label, _ in rows] == ["ham", "spam"]


def test_unrecognized_label_values_are_suppressed() -> None:
    distribution = safe_label_distribution(
        pd.Series(["banking", "07700900123", "https://example.invalid/path"]),
        "scam_type",
    )

    assert distribution == "banking=1;other_or_redacted=2"
    assert "07700900123" not in distribution
