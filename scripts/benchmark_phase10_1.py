"""Phase 10.1 concurrent Docker HTTP benchmark."""

from __future__ import annotations

import csv
import hashlib
import json
import subprocess
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from statistics import mean

import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "reports" / "phase10_1"
BASE = "http://127.0.0.1:8080"
CONCURRENCIES = [1, 5, 10, 25, 50]
REQUESTS_PER_CLIENT = 20
REPETITIONS = 3
WARMUP_REQUESTS = 20
HTTP_TIMEOUT_SECONDS = 5.0
STOP_ERROR_RATE = 0.20
STOP_RESOURCE_PERCENT = 90.0


def quantile(values: list[float], q: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    position = (len(ordered) - 1) * q
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    weight = position - lower
    return ordered[lower] * (1.0 - weight) + ordered[upper] * weight


def http_json(method: str, path: str, payload: dict | None = None) -> tuple[int, float, dict | None]:
    data = None
    headers = {}
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(BASE + path, data=data, headers=headers, method=method)
    started = time.perf_counter()
    try:
        with urllib.request.urlopen(request, timeout=HTTP_TIMEOUT_SECONDS) as response:
            elapsed = (time.perf_counter() - started) * 1000.0
            body = response.read()
            return response.status, elapsed, json.loads(body) if body else None
    except urllib.error.HTTPError as exc:
        elapsed = (time.perf_counter() - started) * 1000.0
        try:
            body = json.loads(exc.read())
        except Exception:
            body = None
        return exc.code, elapsed, body
    except TimeoutError:
        elapsed = (time.perf_counter() - started) * 1000.0
        return 0, elapsed, {"timeout": True}


def parse_memory_mib(value: str) -> float:
    import re

    match = re.match(r"([0-9.]+)", value.strip())
    if not match:
        return 0.0
    number = float(match.group(1))
    unit = value.strip()[match.end():].strip().lower()
    if unit.startswith("g"):
        return number * 1024.0
    if unit.startswith("k"):
        return number / 1024.0
    return number


def docker_stats() -> dict[str, dict[str, float]]:
    result = subprocess.run(
        [
            "docker",
            "stats",
            "--no-stream",
            "--format",
            "{{json .}}",
        ],
        capture_output=True,
        text=True,
        timeout=10,
        check=False,
    )
    output: dict[str, dict[str, float]] = {}
    for line in result.stdout.splitlines():
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        name = str(row.get("Name", ""))
        if "backend" not in name and "postgres" not in name:
            continue
        key = "backend" if "backend" in name else "postgres"
        cpu_text = str(row.get("CPUPerc", "0%")).strip().rstrip("%")
        memory_text = str(row.get("MemUsage", "0MiB / 0MiB")).split("/", 1)[0].strip()
        try:
            cpu = float(cpu_text)
        except ValueError:
            cpu = 0.0
        output[key] = {"cpu_percent": cpu, "memory_mib": parse_memory_mib(memory_text)}
    return output


def resource_sampler(stop: threading.Event) -> tuple[list[dict], threading.Thread]:
    samples: list[dict] = []

    def run() -> None:
        while not stop.is_set():
            sample = docker_stats()
            if sample:
                sample["captured_at"] = datetime.now(timezone.utc).isoformat()
                samples.append(sample)
            stop.wait(0.5)

    thread = threading.Thread(target=run, daemon=True)
    thread.start()
    return samples, thread


def resource_summary(samples: list[dict], container: str) -> dict:
    cpu = [float(sample[container]["cpu_percent"]) for sample in samples if container in sample]
    memory = [float(sample[container]["memory_mib"]) for sample in samples if container in sample]
    return {
        "mean_cpu_percent": round(mean(cpu), 4) if cpu else 0.0,
        "max_cpu_percent": round(max(cpu), 4) if cpu else 0.0,
        "mean_memory_mib": round(mean(memory), 4) if memory else 0.0,
        "max_memory_mib": round(max(memory), 4) if memory else 0.0,
        "sample_count": len(cpu),
    }


def load_development_fixtures() -> list[str]:
    fixture_path = ROOT / "data" / "synthetic" / "financial_scenarios.csv"
    messages: list[str] = []
    with fixture_path.open("r", encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            if row["synthetic_partition"] == "development":
                messages.append(row["synthetic_message"])
    if len(messages) != 60:
        raise RuntimeError(f"Expected 60 development fixtures, found {len(messages)}")
    return messages


def protected_checksums() -> dict:
    import yaml

    phase9 = json.loads((ROOT / "reports" / "phase9" / "results_summary.json").read_text(encoding="utf-8"))
    paths = {
        "historical_model": ROOT / "models" / "phase3" / "selected_pipeline.joblib",
        "frozen_historical_test": ROOT / "data" / "processed" / "uci_sms_spam_test.csv",
        "original_indicators": ROOT / "configs" / "financial_indicators.yaml",
        "original_risk": ROOT / "configs" / "phase4_risk.yaml",
        "refined_indicators": ROOT / "configs" / "financial_indicators_phase7_2_candidate.yaml",
        "refined_risk": ROOT / "configs" / "phase7_2_refined_risk_v1.yaml",
        "synthetic_dataset": ROOT / "data" / "synthetic" / "financial_scenarios.csv",
        "category_mapping": ROOT / "configs" / "financial_threat_categories.yaml",
    }
    result = {}
    for name, path in paths.items():
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        result[name] = {"expected": phase9["checksums"][name], "actual": digest, "matched": digest == phase9["checksums"][name]}
    return result


def run_request(message: str) -> dict:
    status, elapsed, body = http_json("POST", "/api/v1/analyse", {"message": message})
    timeout = bool(body and body.get("timeout"))
    internal = None
    persistence = None
    if isinstance(body, dict):
        internal = body.get("processing_duration_ms")
        persistence = body.get("persistence_status")
    return {
        "status": status,
        "http_latency_ms": elapsed,
        "internal_inference_ms": internal,
        "persistence_status": persistence,
        "timeout": timeout,
    }


def measure_workers(concurrency: int, messages: list[str], request_count: int, rep: int) -> tuple[dict, list[dict]]:
    stop = threading.Event()
    samples, sampler = resource_sampler(stop)

    def worker(client_index: int) -> list[dict]:
        rows = []
        for request_index in range(REQUESTS_PER_CLIENT):
            global_index = client_index * REQUESTS_PER_CLIENT + request_index
            message = messages[(global_index + rep * 7) % len(messages)]
            row = run_request(message)
            row["concurrency"] = concurrency
            row["repetition"] = rep
            row["client_index"] = client_index
            row["request_index"] = request_index
            rows.append(row)
        return rows

    started = time.perf_counter()
    rows: list[dict] = []
    with ThreadPoolExecutor(max_workers=concurrency) as pool:
        futures = [pool.submit(worker, client_index) for client_index in range(concurrency)]
        for future in as_completed(futures):
            rows.extend(future.result())
    elapsed_seconds = time.perf_counter() - started
    stop.set()
    sampler.join(timeout=2)

    statuses: dict[str, int] = {}
    for row in rows:
        key = str(row["status"]) if row["status"] else "timeout"
        statuses[key] = statuses.get(key, 0) + 1
    latencies = [row["http_latency_ms"] for row in rows]
    internal_values = [row["internal_inference_ms"] for row in rows if isinstance(row["internal_inference_ms"], (int, float))]
    successful = statuses.get("200", 0)
    failed = len(rows) - successful
    timeout_count = sum(1 for row in rows if row["timeout"])
    return {
        "concurrency": concurrency,
        "repetition": rep,
        "requests_attempted": len(rows),
        "successful_requests": successful,
        "failed_requests": failed,
        "http_status_distribution": statuses,
        "throughput_rps": round(len(rows) / elapsed_seconds, 4),
        "duration_seconds": round(elapsed_seconds, 4),
        "mean_http_latency_ms": round(mean(latencies), 4) if latencies else 0.0,
        "p50_http_latency_ms": round(quantile(latencies, 0.50), 4),
        "p95_http_latency_ms": round(quantile(latencies, 0.95), 4),
        "p99_http_latency_ms": round(quantile(latencies, 0.99), 4),
        "max_http_latency_ms": round(max(latencies), 4) if latencies else 0.0,
        "mean_internal_inference_ms": round(mean(internal_values), 4) if internal_values else None,
        "p95_internal_inference_ms": round(quantile(internal_values, 0.95), 4) if internal_values else None,
        "error_rate": round(failed / len(rows), 6) if rows else 1.0,
        "timeout_count": timeout_count,
        "persistence_success_count": sum(1 for row in rows if row["persistence_status"] == "stored"),
        "persistence_unavailable_count": sum(1 for row in rows if row["persistence_status"] != "stored"),
        "backend": resource_summary(samples, "backend"),
        "postgres": resource_summary(samples, "postgres"),
    }, rows


def write_csv(path: Path, summary: list[dict]) -> None:
    fields = [
        "concurrency", "repetition", "requests_attempted", "successful_requests",
        "failed_requests", "throughput_rps", "duration_seconds",
        "mean_http_latency_ms", "p50_http_latency_ms", "p95_http_latency_ms",
        "p99_http_latency_ms", "max_http_latency_ms", "mean_internal_inference_ms",
        "p95_internal_inference_ms", "error_rate", "timeout_count",
        "persistence_success_count", "persistence_unavailable_count",
        "backend_mean_cpu_percent", "backend_max_cpu_percent",
        "backend_mean_memory_mib", "backend_max_memory_mib",
        "postgres_mean_cpu_percent", "postgres_max_cpu_percent",
        "postgres_mean_memory_mib", "postgres_max_memory_mib",
        "http_status_distribution",
    ]
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for result in summary:
            writer.writerow({
                "concurrency": result["concurrency"],
                "repetition": result["repetition"],
                "requests_attempted": result["requests_attempted"],
                "successful_requests": result["successful_requests"],
                "failed_requests": result["failed_requests"],
                "throughput_rps": result["throughput_rps"],
                "duration_seconds": result["duration_seconds"],
                "mean_http_latency_ms": result["mean_http_latency_ms"],
                "p50_http_latency_ms": result["p50_http_latency_ms"],
                "p95_http_latency_ms": result["p95_http_latency_ms"],
                "p99_http_latency_ms": result["p99_http_latency_ms"],
                "max_http_latency_ms": result["max_http_latency_ms"],
                "mean_internal_inference_ms": result["mean_internal_inference_ms"],
                "p95_internal_inference_ms": result["p95_internal_inference_ms"],
                "error_rate": result["error_rate"],
                "timeout_count": result["timeout_count"],
                "persistence_success_count": result["persistence_success_count"],
                "persistence_unavailable_count": result["persistence_unavailable_count"],
                "backend_mean_cpu_percent": result["backend"]["mean_cpu_percent"],
                "backend_max_cpu_percent": result["backend"]["max_cpu_percent"],
                "backend_mean_memory_mib": result["backend"]["mean_memory_mib"],
                "backend_max_memory_mib": result["backend"]["max_memory_mib"],
                "postgres_mean_cpu_percent": result["postgres"]["mean_cpu_percent"],
                "postgres_max_cpu_percent": result["postgres"]["max_cpu_percent"],
                "postgres_mean_memory_mib": result["postgres"]["mean_memory_mib"],
                "postgres_max_memory_mib": result["postgres"]["max_memory_mib"],
                "http_status_distribution": json.dumps(result["http_status_distribution"], sort_keys=True),
            })


def write_raw_csv(path: Path, raw: list[dict]) -> None:
    fields = [
        "concurrency", "repetition", "client_index", "request_index", "status",
        "http_latency_ms", "internal_inference_ms", "persistence_status", "timeout",
    ]
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for row in raw:
            writer.writerow(row)


def make_figures(summary: list[dict], environment: dict) -> None:
    levels = sorted(set(row["concurrency"] for row in summary))

    def repeated(field: str) -> list[float]:
        output = []
        for level in levels:
            values = [row[field] for row in summary if row["concurrency"] == level]
            output.append(mean(values))
        return output

    def repeated_nested(container: str, field: str) -> list[float]:
        output = []
        for level in levels:
            values = [
                row[container][field]
                for row in summary
                if row["concurrency"] == level
            ]
            output.append(mean(values))
        return output

    figures = []

    fig, ax = plt.subplots(figsize=(8, 5))
    ax.plot(levels, repeated("p95_http_latency_ms"), marker="o")
    ax.axhline(1000.0, color="tab:red", linestyle="--", label="Original 1-second target (context)")
    ax.set_xlabel("Concurrent clients")
    ax.set_ylabel("Mean repeated P95 HTTP latency (ms)")
    ax.set_title("Phase 10.1: Concurrency versus P95 latency")
    ax.grid(alpha=0.3)
    ax.legend()
    figures.append(fig)

    fig, ax = plt.subplots(figsize=(8, 5))
    ax.plot(levels, repeated("throughput_rps"), marker="o", color="tab:green")
    ax.set_xlabel("Concurrent clients")
    ax.set_ylabel("Mean repeated throughput (requests/s)")
    ax.set_title("Phase 10.1: Concurrency versus throughput")
    ax.grid(alpha=0.3)
    figures.append(fig)

    fig, ax = plt.subplots(figsize=(8, 5))
    ax.plot(levels, [value * 100.0 for value in repeated("error_rate")], marker="o", color="tab:red")
    ax.set_xlabel("Concurrent clients")
    ax.set_ylabel("Mean repeated error rate (%)")
    ax.set_title("Phase 10.1: Concurrency versus error rate")
    ax.grid(alpha=0.3)
    figures.append(fig)

    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    axes[0].plot(levels, repeated_nested("backend", "mean_cpu_percent"), marker="o", label="Mean")
    axes[0].set_title("Backend CPU")
    axes[0].set_xlabel("Concurrent clients")
    axes[0].set_ylabel("Docker CPU (%)")
    axes[0].grid(alpha=0.3)
    axes[1].plot(levels, repeated_nested("postgres", "mean_cpu_percent"), marker="o", label="Mean", color="tab:orange")
    axes[1].set_title("PostgreSQL CPU")
    axes[1].set_xlabel("Concurrent clients")
    axes[1].set_ylabel("Docker CPU (%)")
    axes[1].grid(alpha=0.3)
    fig.suptitle("Phase 10.1: Container CPU utilisation")
    figures.append(fig)

    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    axes[0].plot(levels, repeated_nested("backend", "mean_memory_mib"), marker="o", label="Mean")
    axes[0].set_title("Backend memory")
    axes[0].set_xlabel("Concurrent clients")
    axes[0].set_ylabel("Memory (MiB)")
    axes[0].grid(alpha=0.3)
    axes[1].plot(levels, repeated_nested("postgres", "mean_memory_mib"), marker="o", label="Mean", color="tab:orange")
    axes[1].set_title("PostgreSQL memory")
    axes[1].set_xlabel("Concurrent clients")
    axes[1].set_ylabel("Memory (MiB)")
    axes[1].grid(alpha=0.3)
    fig.suptitle("Phase 10.1: Container memory utilisation")
    figures.append(fig)

    names = [
        "phase10_1_p95_latency.png",
        "phase10_1_throughput.png",
        "phase10_1_error_rate.png",
        "phase10_1_cpu.png",
        "phase10_1_memory.png",
    ]
    for fig, name in zip(figures, names):
        fig.tight_layout()
        fig.savefig(OUTPUT / name, dpi=160, bbox_inches="tight")

    pdf_path = OUTPUT / "phase10_1_summary.pdf"
    with PdfPages(pdf_path) as pdf:
        for fig in figures:
            pdf.savefig(fig, bbox_inches="tight")
        summary_rows = []
        for level in levels:
            rows = [row for row in summary if row["concurrency"] == level]
            summary_rows.append([
                str(level),
                f"{mean(row['throughput_rps'] for row in rows):.2f}",
                f"{mean(row['p95_http_latency_ms'] for row in rows):.2f}",
                f"{mean(row['error_rate'] for row in rows) * 100:.4f}",
            ])
        fig, ax = plt.subplots(figsize=(10, 4))
        ax.axis("off")
        table = ax.table(
            cellText=summary_rows,
            colLabels=["Concurrent clients", "Throughput (RPS)", "Mean P95 (ms)", "Mean error (%)"],
            loc="center",
            cellLoc="center",
        )
        table.auto_set_font_size(False)
        table.set_fontsize(9)
        table.scale(1.0, 1.5)
        ax.set_title("Phase 10.1 Summary Comparison")
        pdf.savefig(fig, bbox_inches="tight")
        plt.close(fig)

    for fig in figures:
        plt.close(fig)


def main() -> None:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    checksums = protected_checksums()
    if not all(item["matched"] for item in checksums.values()):
        raise RuntimeError("Protected checksum mismatch before benchmarking")

    model_status, _, model_info = http_json("GET", "/api/v1/model/info")
    risk_status, _, risk_info = http_json("GET", "/api/v1/risk/info")
    health_status, _, health = http_json("GET", "/health")
    ready_status, _, ready = http_json("GET", "/ready")
    if model_status != 200 or risk_status != 200 or health_status != 200 or ready_status != 200:
        raise RuntimeError("Model, risk, health or readiness precondition failed")

    messages = load_development_fixtures()

    warm_status, warm_elapsed, warm_body = http_json("POST", "/api/v1/analyse", {"message": messages[0]})
    warm_latencies = []
    warm_internal = []
    for _ in range(WARMUP_REQUESTS - 1):
        status, elapsed, body = http_json("POST", "/api/v1/analyse", {"message": messages[_ % len(messages)]})
        warm_latencies.append(elapsed)
        if isinstance(body, dict) and isinstance(body.get("processing_duration_ms"), (int, float)):
            warm_internal.append(body["processing_duration_ms"])
    warm_latencies.insert(0, warm_elapsed)

    raw_rows: list[dict] = []
    repetitions: list[dict] = []
    stopped = False
    stop_reason = None
    tested_concurrencies = []

    for concurrency in CONCURRENCIES:
        tested_concurrencies.append(concurrency)
        for rep in range(1, REPETITIONS + 1):
            result, rows = measure_workers(concurrency, messages, concurrency * REQUESTS_PER_CLIENT, rep)
            repetitions.append(result)
            raw_rows.extend(rows)
            if result["error_rate"] >= STOP_ERROR_RATE:
                stopped = True
                stop_reason = f"Stopped after repetition {rep} at concurrency {concurrency}: error rate reached {result['error_rate']:.1%}"
                break
            high_cpu = max(
                result["backend"]["max_cpu_percent"],
                result["postgres"]["max_cpu_percent"],
            )
            if high_cpu >= STOP_RESOURCE_PERCENT:
                stopped = True
                stop_reason = f"Stopped after repetition {rep} at concurrency {concurrency}: container CPU reached {high_cpu:.2f}%"
                break
        if stopped:
            break

    leveled = []
    for concurrency in tested_concurrencies:
        rows = [row for row in repetitions if row["concurrency"] == concurrency]
        if not rows:
            continue
        leveled.append({
            "concurrency": concurrency,
            "requests_attempted": sum(row["requests_attempted"] for row in rows),
            "successful_requests": sum(row["successful_requests"] for row in rows),
            "failed_requests": sum(row["failed_requests"] for row in rows),
            "error_rate": round(sum(row["failed_requests"] for row in rows) / sum(row["requests_attempted"] for row in rows), 6),
            "timeout_count": sum(row["timeout_count"] for row in rows),
            "mean_throughput_rps": round(mean(row["throughput_rps"] for row in rows), 4),
            "mean_http_latency_ms": round(mean(row["mean_http_latency_ms"] for row in rows), 4),
            "p50_http_latency_ms": round(mean(row["p50_http_latency_ms"] for row in rows), 4),
            "p95_http_latency_ms": round(mean(row["p95_http_latency_ms"] for row in rows), 4),
            "p99_http_latency_ms": round(mean(row["p99_http_latency_ms"] for row in rows), 4),
            "max_http_latency_ms": round(max(row["max_http_latency_ms"] for row in rows), 4),
            "mean_internal_inference_ms": round(mean(row["mean_internal_inference_ms"] for row in rows if row["mean_internal_inference_ms"] is not None), 4),
            "persistence_success_count": sum(row["persistence_success_count"] for row in rows),
            "persistence_unavailable_count": sum(row["persistence_unavailable_count"] for row in rows),
            "http_status_distribution": {
                status: sum(row["http_status_distribution"].get(status, 0) for row in rows)
                for status in sorted({status for row in rows for status in row["http_status_distribution"]})
            },
            "backend": {
                "mean_cpu_percent": round(mean(row["backend"]["mean_cpu_percent"] for row in rows), 4),
                "max_cpu_percent": round(max(row["backend"]["max_cpu_percent"] for row in rows), 4),
                "mean_memory_mib": round(mean(row["backend"]["mean_memory_mib"] for row in rows), 4),
                "max_memory_mib": round(max(row["backend"]["max_memory_mib"] for row in rows), 4),
            },
            "postgres": {
                "mean_cpu_percent": round(mean(row["postgres"]["mean_cpu_percent"] for row in rows), 4),
                "max_cpu_percent": round(max(row["postgres"]["max_cpu_percent"] for row in rows), 4),
                "mean_memory_mib": round(mean(row["postgres"]["mean_memory_mib"] for row in rows), 4),
                "max_memory_mib": round(max(row["postgres"]["max_memory_mib"] for row in rows), 4),
            },
        })

    write_csv(OUTPUT / "phase10_1_results.csv", repetitions)
    write_raw_csv(OUTPUT / "phase10_1_raw_requests.csv", raw_rows)
    make_figures(repetitions, {})

    summary = {
        "phase": "10.1",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "protected_checksums": checksums,
        "running_versions": {
            "model": model_info,
            "risk": risk_info,
            "health_status": health,
            "readiness_status": ready,
        },
        "methodology": {
            "fixture_source": "data/synthetic/financial_scenarios.csv",
            "fixture_partition": "development",
            "fixture_count": 60,
            "heldout_text_or_outcomes_used": False,
            "concurrency_levels_requested": CONCURRENCIES,
            "concurrency_levels_tested": tested_concurrencies,
            "requests_per_client": REQUESTS_PER_CLIENT,
            "warmup_requests": WARMUP_REQUESTS,
            "repetitions": REPETITIONS,
            "http_timeout_seconds": HTTP_TIMEOUT_SECONDS,
            "stop_error_rate": STOP_ERROR_RATE,
            "stop_resource_cpu_percent": STOP_RESOURCE_PERCENT,
            "stop_reason": stop_reason,
            "browser_observed_latency_measured": False,
            "browser_observed_note": "Browser timing was not added to the concurrent load matrix; this distinction is HTTP wall time versus internal processing time.",
        },
        "warmup": {
            "requests": WARMUP_REQUESTS,
            "mean_http_latency_ms": round(mean(warm_latencies), 4),
            "p95_http_latency_ms": round(quantile(warm_latencies, 0.95), 4),
            "mean_internal_inference_ms": round(mean(warm_internal), 4) if warm_internal else None,
        },
        "levels": leveled,
        "repetitions_detail": repetitions,
    }
    (OUTPUT / "phase10_1_results_summary.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True),
        encoding="utf-8",
    )
    print(json.dumps({
        "output": str(OUTPUT),
        "levels_tested": tested_concurrencies,
        "stop_reason": stop_reason,
    }, sort_keys=True))


if __name__ == "__main__":
    main()
