"""Compare local analysis API timings with persistence enabled and disabled."""

from __future__ import annotations

import csv
import json
import platform
import statistics
import sys
import time
from pathlib import Path
from urllib.parse import urlparse

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import psutil
from fastapi.testclient import TestClient
from sqlalchemy import delete, text

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.core.config import get_settings
from backend.app.main import create_app
from backend.app.models.analysis import AnalysisRecord


OUTPUT_DIR = PROJECT_ROOT / "reports" / "phase6"
SAMPLE_COUNT = 20


def percentile(values: list[float], percentile_value: float) -> float:
    ordered = sorted(values)
    position = (len(ordered) - 1) * percentile_value
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    fraction = position - lower
    return ordered[lower] + (ordered[upper] - ordered[lower]) * fraction


def _app_settings(settings, enabled: bool):
    return settings.model_copy(
        update={
            "database_enabled": enabled,
            "analysis_persistence_policy": "best_effort",
        }
    )


def main() -> None:
    settings = get_settings()
    parsed = urlparse(settings.database_url or "")
    database_name = parsed.path.lstrip("/")
    if (
        not settings.database_enabled
        or parsed.hostname not in {"127.0.0.1", "localhost", "::1"}
        or database_name.endswith("_test")
    ):
        raise SystemExit(
            "Benchmark requires the configured loopback development database, "
            "not a *_test database."
        )

    process = psutil.Process()
    start_cpu = process.cpu_times()
    start_rss = process.memory_info().rss
    peak_rss = start_rss
    rows: list[dict[str, int | float | str]] = []
    created_analysis_ids = []
    with TestClient(create_app(settings=_app_settings(settings, False))) as client:
        warmup = client.post(
            "/api/v1/analyse",
            json={"message": "Fictional Northstar account activity notice."},
        )
        if warmup.status_code != 200 or warmup.json()["persistence_status"] != "disabled":
            raise SystemExit("Persistence-disabled warm-up failed.")
        for sample in range(SAMPLE_COUNT):
            message = (
                f"Fictional Northstar Credit Union transaction notice sample {sample}."
            )
            start = time.perf_counter()
            response = client.post("/api/v1/analyse", json={"message": message})
            elapsed_ms = (time.perf_counter() - start) * 1000
            if response.status_code != 200:
                raise SystemExit("Persistence-disabled benchmark request failed.")
            result = response.json()
            if result["persistence_status"] != "disabled":
                raise SystemExit("Unexpected persistence-disabled result.")
            rows.append(
                {
                    "mode": "persistence_disabled",
                    "sample": sample + 1,
                    "client_observed_ms": elapsed_ms,
                    "analysis_only_ms": result["processing_duration_ms"],
                    "http_status": response.status_code,
                }
            )
            peak_rss = max(peak_rss, process.memory_info().rss)

    with TestClient(create_app(settings=_app_settings(settings, True))) as client:
        with client.app.state.database_runtime.engine.connect() as connection:
            postgres_version = connection.execute(
                text("SELECT current_setting('server_version')")
            ).scalar_one()
        warmup = client.post(
            "/api/v1/analyse",
            json={"message": "Fictional Northstar account activity notice."},
        )
        if warmup.status_code != 200 or warmup.json()["persistence_status"] != "stored":
            raise SystemExit("Persistence-enabled warm-up failed.")
        created_analysis_ids.append(warmup.json()["analysis_id"])
        for sample in range(SAMPLE_COUNT):
            message = (
                f"Fictional Northstar Credit Union transaction notice sample {sample}."
            )
            start = time.perf_counter()
            response = client.post("/api/v1/analyse", json={"message": message})
            elapsed_ms = (time.perf_counter() - start) * 1000
            if response.status_code != 200:
                raise SystemExit("Persistence-enabled benchmark request failed.")
            result = response.json()
            if result["persistence_status"] != "stored":
                raise SystemExit("Analysis metadata did not persist.")
            created_analysis_ids.append(result["analysis_id"])
            rows.append(
                {
                    "mode": "persistence_enabled",
                    "sample": sample + 1,
                    "client_observed_ms": elapsed_ms,
                    "analysis_only_ms": result["processing_duration_ms"],
                    "http_status": response.status_code,
                }
            )
            peak_rss = max(peak_rss, process.memory_info().rss)

        with client.app.state.database_runtime.session_factory.begin() as session:
            session.execute(
                delete(AnalysisRecord).where(
                    AnalysisRecord.analysis_id.in_(created_analysis_ids)
                )
            )

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    csv_path = OUTPUT_DIR / "database_persistence_benchmark.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(
            stream,
            fieldnames=[
                "mode",
                "sample",
                "client_observed_ms",
                "analysis_only_ms",
                "http_status",
            ],
        )
        writer.writeheader()
        writer.writerows(rows)

    summaries = {}
    for mode in ("persistence_disabled", "persistence_enabled"):
        values = [
            float(row["client_observed_ms"])
            for row in rows
            if row["mode"] == mode
        ]
        summaries[mode] = {
            "samples": len(values),
            "median_client_observed_ms": statistics.median(values),
            "p95_client_observed_ms": percentile(values, 0.95),
            "p99_client_observed_ms": percentile(values, 0.99),
        }
    cpu_after = process.cpu_times()
    metadata = {
        "evidence_type": "local persistence overhead comparison; not acceptance or production capacity evidence",
        "measurement_boundary": (
            "Python FastAPI TestClient caller wall time around the in-process ASGI "
            "request; includes validation, inference, persistence where enabled, "
            "serialization and test-client overhead; excludes network transport."
        ),
        "warmup_requests_per_mode": 1,
        "measured_requests_per_mode": SAMPLE_COUNT,
        "concurrency": 1,
        "request_mix": "Fictional short bank-notification SMS without URLs.",
        "all_http_requests_succeeded": all(row["http_status"] == 200 for row in rows),
        "postgresql_version": postgres_version,
        "database_name": database_name,
        "hardware": {
            "platform": platform.platform(),
            "processor": platform.processor() or "not reported by operating system",
            "logical_cpu_count": psutil.cpu_count(logical=True),
            "physical_memory_bytes": psutil.virtual_memory().total,
            "process_cpu_seconds": (
                cpu_after.user + cpu_after.system - start_cpu.user - start_cpu.system
            ),
            "process_peak_rss_bytes": peak_rss,
            "process_start_rss_bytes": start_rss,
        },
        "results": summaries,
        "raw_sms_saved": False,
        "analysis_records_cleaned_up": len(created_analysis_ids),
    }
    json_path = OUTPUT_DIR / "database_persistence_benchmark.json"
    json_path.write_text(
        json.dumps(metadata, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )

    figure, axis = plt.subplots(figsize=(8, 5))
    labels = ["Persistence disabled", "Persistence enabled"]
    medians = [
        summaries["persistence_disabled"]["median_client_observed_ms"],
        summaries["persistence_enabled"]["median_client_observed_ms"],
    ]
    p95s = [
        summaries["persistence_disabled"]["p95_client_observed_ms"],
        summaries["persistence_enabled"]["p95_client_observed_ms"],
    ]
    axis.bar(labels, medians, color=["#4c78a8", "#f58518"])
    axis.scatter(labels, p95s, color="#222222", label="P95")
    axis.set_ylabel("Client-observed request time (ms)")
    axis.set_title("Local analysis request timing by persistence mode")
    axis.legend()
    figure.tight_layout()
    figure.savefig(OUTPUT_DIR / "database_persistence_benchmark.png", dpi=160)
    figure.savefig(OUTPUT_DIR / "database_persistence_benchmark.pdf")
    plt.close(figure)
    print(
        f"Saved {SAMPLE_COUNT} measurements per mode "
        f"({len(rows)} total); all requests succeeded; cleaned "
        f"{len(created_analysis_ids)} "
        "temporary analysis rows."
    )


if __name__ == "__main__":
    main()
