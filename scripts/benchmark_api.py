"""Run a small real-HTTP local API benchmark with fictional request bodies."""

from __future__ import annotations

import asyncio
import csv
import json
import os
import platform
import socket
import statistics
import threading
import time
from pathlib import Path

import httpx
import matplotlib
import psutil
import uvicorn

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from backend.app.main import create_app


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "reports" / "phase5" / "api_performance.json"
CSV_OUTPUT = ROOT / "reports" / "phase5" / "api_performance.csv"
FIGURE_OUTPUT = ROOT / "reports" / "phase5" / "figures" / "api_latency.png"
MESSAGE = (
    "Northstar Community Bank: review a fictional account notice in the official app."
)
REQUESTS_PER_CLIENT = 20
CONCURRENCY_LEVELS = (1, 5, 10)


def _available_port() -> int:
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        return int(listener.getsockname()[1])


async def _wait_until_ready(base_url: str, timeout_seconds: float = 60) -> float:
    start = time.perf_counter()
    async with httpx.AsyncClient(timeout=2) as client:
        while time.perf_counter() - start < timeout_seconds:
            try:
                response = await client.get(f"{base_url}/ready")
                if response.status_code == 200:
                    return (time.perf_counter() - start) * 1000
            except httpx.HTTPError:
                await asyncio.sleep(0.05)
    raise TimeoutError("Local API did not become ready within 60 seconds.")


async def _run_client(base_url: str, client_number: int) -> list[dict]:
    samples = []
    async with httpx.AsyncClient(base_url=base_url, timeout=30) as client:
        for request_number in range(REQUESTS_PER_CLIENT):
            start = time.perf_counter()
            response = await client.post("/api/v1/analyse", json={"message": MESSAGE})
            elapsed_ms = (time.perf_counter() - start) * 1000
            samples.append(
                {
                    "client": client_number,
                    "request": request_number,
                    "latency_ms": elapsed_ms,
                    "status_code": response.status_code,
                }
            )
    return samples


def _percentile(values: list[float], percentile: float) -> float:
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    position = (len(ordered) - 1) * percentile
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    fraction = position - lower
    return ordered[lower] * (1 - fraction) + ordered[upper] * fraction


async def _run_workloads(base_url: str) -> list[dict]:
    output = []
    for concurrency in CONCURRENCY_LEVELS:
        started = time.perf_counter()
        per_client = await asyncio.gather(
            *(_run_client(base_url, client) for client in range(concurrency))
        )
        duration = time.perf_counter() - started
        samples = [sample for batch in per_client for sample in batch]
        latencies = [sample["latency_ms"] for sample in samples]
        successes = sum(sample["status_code"] == 200 for sample in samples)
        output.append(
            {
                "concurrent_clients": concurrency,
                "requests": len(samples),
                "duration_seconds": duration,
                "throughput_requests_per_second": len(samples) / duration,
                "successes": successes,
                "errors": len(samples) - successes,
                "error_rate": (len(samples) - successes) / len(samples),
                "latency_ms": {
                    "min": min(latencies),
                    "median": statistics.median(latencies),
                    "p95": _percentile(latencies, 0.95),
                    "p99": _percentile(latencies, 0.99),
                    "max": max(latencies),
                },
            }
        )
    return output


def main() -> None:
    port = _available_port()
    config = uvicorn.Config(
        create_app(),
        host="127.0.0.1",
        port=port,
        log_level="error",
        access_log=False,
        lifespan="on",
    )
    server = uvicorn.Server(config)
    process = psutil.Process(os.getpid())
    cpu_before = process.cpu_times()
    peak_rss = [process.memory_info().rss]
    sampling = threading.Event()

    def sample_memory() -> None:
        while not sampling.wait(0.05):
            peak_rss[0] = max(peak_rss[0], process.memory_info().rss)

    sampler = threading.Thread(target=sample_memory, daemon=True)
    sampler.start()
    thread = threading.Thread(target=server.run, daemon=True)
    process_start = time.perf_counter()
    thread.start()
    base_url = f"http://127.0.0.1:{port}"
    try:
        cold_start_ms = asyncio.run(_wait_until_ready(base_url))
        warm_start = time.perf_counter()
        warm_response = httpx.post(
            f"{base_url}/api/v1/analyse",
            json={"message": MESSAGE},
            timeout=30,
        )
        warm_latency_ms = (time.perf_counter() - warm_start) * 1000
        if warm_response.status_code != 200:
            raise RuntimeError(
                f"Warm-up analysis failed with HTTP {warm_response.status_code}."
            )
        workloads = asyncio.run(_run_workloads(base_url))
    finally:
        sampling.set()
        sampler.join(timeout=2)
        server.should_exit = True
        thread.join(timeout=30)
    if thread.is_alive():
        raise RuntimeError("The local API server did not shut down cleanly.")

    cpu_after = process.cpu_times()
    cpu_seconds = (
        cpu_after.user
        + cpu_after.system
        - cpu_before.user
        - cpu_before.system
    )
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    report = {
        "measurement_boundary": (
            "Real local HTTP via HTTPX to loopback Uvicorn; includes client and "
            "loopback overhead; excludes cold start from warm request latencies."
        ),
        "cold_start_to_ready_ms": cold_start_ms,
        "process_launch_to_ready_ms": cold_start_ms,
        "warm_single_request_ms": warm_latency_ms,
        "workload": {
            "message_source": "fictional static input",
            "requests_per_client": REQUESTS_PER_CLIENT,
            "concurrency_levels": workloads,
        },
        "hardware": {
            "platform": platform.platform(),
            "processor": platform.processor() or "not reported by platform module",
            "logical_cpus": psutil.cpu_count(logical=True),
            "physical_cpus": psutil.cpu_count(logical=False),
            "ram_bytes": psutil.virtual_memory().total,
            "process_cpu_seconds_during_measurement": cpu_seconds,
            "process_peak_rss_bytes_during_measurement": peak_rss[0],
        },
        "software": {
            "python": platform.python_version(),
            "fastapi": __import__("fastapi").__version__,
            "uvicorn": uvicorn.__version__,
            "httpx": httpx.__version__,
        },
        "limitations": [
            "Single local machine and one process; not production scalability evidence.",
            "P99 values from these small samples are descriptive and unstable.",
            "CPU and RSS include this benchmark client and server in one process.",
        ],
    }
    OUTPUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    with CSV_OUTPUT.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(
            stream,
            fieldnames=[
                "concurrent_clients",
                "requests",
                "duration_seconds",
                "throughput_requests_per_second",
                "successes",
                "errors",
                "error_rate",
                "latency_min_ms",
                "latency_median_ms",
                "latency_p95_ms",
                "latency_p99_ms",
                "latency_max_ms",
            ],
        )
        writer.writeheader()
        for workload in workloads:
            writer.writerow(
                {
                    **{
                        key: workload[key]
                        for key in (
                            "concurrent_clients",
                            "requests",
                            "duration_seconds",
                            "throughput_requests_per_second",
                            "successes",
                            "errors",
                            "error_rate",
                        )
                    },
                    "latency_min_ms": workload["latency_ms"]["min"],
                    "latency_median_ms": workload["latency_ms"]["median"],
                    "latency_p95_ms": workload["latency_ms"]["p95"],
                    "latency_p99_ms": workload["latency_ms"]["p99"],
                    "latency_max_ms": workload["latency_ms"]["max"],
                }
            )
    FIGURE_OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    levels = [item["concurrent_clients"] for item in workloads]
    medians = [item["latency_ms"]["median"] for item in workloads]
    p95s = [item["latency_ms"]["p95"] for item in workloads]
    figure, axis = plt.subplots(figsize=(7.2, 4.2))
    width = 0.36
    positions = list(range(len(levels)))
    axis.bar([x - width / 2 for x in positions], medians, width, label="Median")
    axis.bar([x + width / 2 for x in positions], p95s, width, label="P95")
    axis.set_xticks(positions, [str(level) for level in levels])
    axis.set_xlabel("Sequential HTTP clients")
    axis.set_ylabel("Client-observed latency (ms)")
    axis.set_title("Local FastAPI smoke benchmark")
    axis.legend()
    figure.tight_layout()
    figure.savefig(FIGURE_OUTPUT, dpi=160)
    plt.close(figure)
    print(f"Saved local HTTP measurements to {OUTPUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
