# Phase 5 Preliminary API Performance Report

## Method

Measured actual HTTP requests from HTTPX to a local Uvicorn server on loopback using one process and a fictional static SMS. The client made 20 sequential analysis requests at each concurrency level (1, 5 and 10 clients), 320 total, after a separate warm-up request. Cold startup is process launch to the first successful `/ready` response. Per-request latency includes client and loopback overhead; startup is excluded from warm request latency. CPU and RSS include both client and server because the benchmark runs them in one process.

## Results

| Concurrent sequential clients | Requests | Duration (s) | Throughput (req/s) | Errors | Median (ms) | P95 (ms) | P99 (ms) |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 20 | 0.570 | 35.10 | 0 | 25.44 | 34.21 | 40.22 |
| 5 | 100 | 2.610 | 38.31 | 0 | 122.13 | 158.36 | 289.74 |
| 10 | 200 | 4.756 | 42.05 | 0 | 220.69 | 291.85 | 439.88 |

- Cold startup to readiness: **6,669 ms**.
- Warm single-request latency: **67.92 ms**.
- HTTP errors: **0/320**; error rate **0%** for this run.
- Process CPU during measurement: **12.61 seconds**.
- Peak sampled process RSS: **223,629,312 bytes** (~213.3 MiB).

## Machine and software

- Windows 10 (build reported by platform: `10.0.26300`); Intel 64 Family 6 Model 158 processor.
- 12 logical CPUs, 6 physical CPUs; installed RAM 34,064,781,312 bytes (~31.7 GiB).
- Python 3.10.11, FastAPI 0.115.12, Uvicorn 0.34.0, HTTPX 0.28.1.

## Limitations

P99 from 20, 100 and 200 observations is descriptive and unstable. Measurements include loopback/client overhead, use one process/machine, and do not establish production capacity or deployment behavior. The 10-client level is 200 requests after preceding lower-concurrency levels in the same process; Phase 9 must still measure the acceptance workload independently under its full system/deployment conditions.

Raw measurements are in `reports/phase5/api_performance.json` and `.csv`; `reports/phase5/figures/api_latency.png` visualises median and P95 latency.
