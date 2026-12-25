"""Acquire only reviewed, fixed-source Phase 2A dataset assets."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import tempfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from urllib.parse import urljoin, urlparse

import requests


ROOT = Path(__file__).resolve().parents[1]
ALLOWED_HOSTS = {"archive.ics.uci.edu", "raw.githubusercontent.com"}
TIMEOUT = (15, 60)
MAX_DOWNLOAD_BYTES = 20 * 1024 * 1024
MAX_UCI_ARCHIVE_EXPANDED_BYTES = 10 * 1024 * 1024
MAX_REDIRECTS = 5


class AcquisitionError(RuntimeError):
    pass


def validate_url(url: str) -> None:
    parsed = urlparse(url)
    try:
        port = parsed.port
    except ValueError as exc:
        raise AcquisitionError("Source or redirect URL has an invalid port.") from exc
    if (
        parsed.scheme != "https"
        or parsed.hostname not in ALLOWED_HOSTS
        or port not in (None, 443)
        or parsed.username is not None
        or parsed.password is not None
    ):
        raise AcquisitionError("Source or redirect URL is outside the reviewed HTTPS host allowlist.")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def download_asset(session: requests.Session, url: str, destination: Path) -> dict[str, object]:
    validate_url(url)
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists():
        return {
            "status": "already_present",
            "bytes": destination.stat().st_size,
            "sha256": sha256_file(destination),
            "final_url": None,
        }

    current_url = url
    for redirect_number in range(MAX_REDIRECTS + 1):
        validate_url(current_url)
        response = session.get(
            current_url,
            allow_redirects=False,
            stream=True,
            timeout=TIMEOUT,
        )
        if response.status_code in {301, 302, 303, 307, 308}:
            location = response.headers.get("Location")
            response.close()
            if not location or redirect_number == MAX_REDIRECTS:
                raise AcquisitionError("Missing or excessive redirect while acquiring a reviewed source.")
            current_url = urljoin(current_url, location)
            validate_url(current_url)
            continue
        if response.status_code != 200:
            status = response.status_code
            response.close()
            raise AcquisitionError(f"Reviewed source returned HTTP {status}.")

        content_length = response.headers.get("Content-Length")
        if content_length and int(content_length) > MAX_DOWNLOAD_BYTES:
            response.close()
            raise AcquisitionError("Reviewed source exceeds the configured download size limit.")

        temporary_path: Path | None = None
        digest = hashlib.sha256()
        written = 0
        try:
            with tempfile.NamedTemporaryFile(
                mode="wb",
                dir=destination.parent,
                prefix=".download-",
                suffix=".part",
                delete=False,
            ) as output:
                temporary_path = Path(output.name)
                for chunk in response.iter_content(chunk_size=1024 * 64):
                    if not chunk:
                        continue
                    written += len(chunk)
                    if written > MAX_DOWNLOAD_BYTES:
                        raise AcquisitionError("Reviewed source exceeds the configured download size limit.")
                    digest.update(chunk)
                    output.write(chunk)
            os.replace(temporary_path, destination)
        except Exception:
            if temporary_path is not None:
                temporary_path.unlink(missing_ok=True)
            raise
        finally:
            response.close()

        return {
            "status": "downloaded",
            "bytes": written,
            "sha256": digest.hexdigest(),
            "final_url": current_url,
        }

    raise AcquisitionError("Redirect limit exceeded.")


def safe_extract_uci(archive_path: Path, destination: Path) -> list[dict[str, object]]:
    allowed_files = {"SMSSpamCollection", "readme"}
    destination.mkdir(parents=True, exist_ok=True)
    extracted: list[dict[str, object]] = []

    with zipfile.ZipFile(archive_path) as archive:
        members = archive.infolist()
        total_size = sum(member.file_size for member in members)
        if total_size > MAX_UCI_ARCHIVE_EXPANDED_BYTES:
            raise AcquisitionError("UCI archive exceeds the configured expanded-size limit.")

        validated: list[tuple[zipfile.ZipInfo, Path]] = []
        found_files: set[str] = set()
        for member in members:
            pure_path = PurePosixPath(member.filename)
            if (
                pure_path.is_absolute()
                or ".." in pure_path.parts
                or "\\" in member.filename
                or (pure_path.parts and ":" in pure_path.parts[0])
            ):
                raise AcquisitionError("UCI archive contains an unsafe path.")
            if member.is_dir():
                continue
            if len(pure_path.parts) != 1 or pure_path.name not in allowed_files:
                raise AcquisitionError("UCI archive contains an unreviewed file.")
            if member.file_size > MAX_UCI_ARCHIVE_EXPANDED_BYTES:
                raise AcquisitionError("UCI archive member exceeds the configured size limit.")
            if pure_path.name in found_files:
                raise AcquisitionError("UCI archive contains duplicate member names.")
            found_files.add(pure_path.name)
            validated.append((member, destination / pure_path.name))

        if "SMSSpamCollection" not in found_files:
            raise AcquisitionError("UCI archive is missing the expected SMS collection file.")

        for member, output_path in validated:
            if output_path.exists():
                extracted.append(
                    {
                        "path": str(output_path.relative_to(ROOT)),
                        "status": "already_present",
                        "bytes": output_path.stat().st_size,
                        "sha256": sha256_file(output_path),
                    }
                )
                continue
            with archive.open(member) as source, output_path.open("wb") as output:
                shutil.copyfileobj(source, output, length=1024 * 64)
            extracted.append(
                {
                    "path": str(output_path.relative_to(ROOT)),
                    "status": "extracted",
                    "bytes": output_path.stat().st_size,
                    "sha256": sha256_file(output_path),
                }
            )
    return extracted


def acquire() -> dict[str, object]:
    assets = [
        {
            "dataset_id": "uci_sms_spam_collection",
            "url": "https://archive.ics.uci.edu/static/public/228/sms+spam+collection.zip",
            "path": "data/raw/uci_sms_spam/source.zip",
        },
        {
            "dataset_id": "smishing_dataset_imc25",
            "url": "https://raw.githubusercontent.com/reportsmishing/Smishing-Dataset-IMC25/a6175560b57387199871e51fbef6bc523d2516b4/dataset/final_dataset_output.csv",
            "path": "data/raw/smishing_imc25/final_dataset_output.csv",
        },
        {
            "dataset_id": "smishing_dataset_imc25",
            "url": "https://raw.githubusercontent.com/reportsmishing/Smishing-Dataset-IMC25/a6175560b57387199871e51fbef6bc523d2516b4/dataset/time_day.csv",
            "path": "data/raw/smishing_imc25/time_day.csv",
        },
        {
            "dataset_id": "smishing_dataset_imc25",
            "url": "https://raw.githubusercontent.com/reportsmishing/Smishing-Dataset-IMC25/a6175560b57387199871e51fbef6bc523d2516b4/README.md",
            "path": "data/raw/smishing_imc25/README.md",
        },
        {
            "dataset_id": "smishing_dataset_imc25",
            "url": "https://raw.githubusercontent.com/reportsmishing/Smishing-Dataset-IMC25/a6175560b57387199871e51fbef6bc523d2516b4/LICENSE.txt",
            "path": "data/raw/smishing_imc25/LICENSE.txt",
        },
    ]

    session = requests.Session()
    session.headers.update({"User-Agent": "FinGuard-AI-Phase2A/1.0"})
    entries: list[dict[str, object]] = []
    for asset in assets:
        destination = ROOT / str(asset["path"])
        outcome = download_asset(session, str(asset["url"]), destination)
        entries.append(
            {
                **asset,
                **outcome,
                "acquired_at_utc": datetime.now(timezone.utc).isoformat(),
            }
        )
    entries.extend(
        safe_extract_uci(
            ROOT / "data/raw/uci_sms_spam/source.zip",
            ROOT / "data/raw/uci_sms_spam",
        )
    )
    return {
        "schema_version": 1,
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "datasets_not_acquired": {
            "sms_phishing_dataset_2024": "Deferred: data-rights scope and destination-number privacy review are unresolved."
        },
        "assets": entries,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--report",
        type=Path,
        default=ROOT / "reports/evidence/dataset_acquisition_report.json",
        help="Path for the machine-readable acquisition report.",
    )
    args = parser.parse_args()
    report = acquire()
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    total_assets = len(report["assets"])
    print(f"Acquisition complete: {total_assets} reviewed assets recorded; report: {args.report}")


if __name__ == "__main__":
    main()
