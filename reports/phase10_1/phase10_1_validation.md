# Phase 10.1 Validation

## Pre-benchmark validation

- Docker Engine and Compose available.
- All three application containers running and healthy after the benchmark.
- `/health`: `alive`.
- `/ready`: model, risk engine, database and persistence all available.
- Running model: Logistic Regression historical spam model, classification threshold 0.5.
- Running risk version: `phase7_2-refined-risk-v1`.
- Running indicator catalogue: `financial-indicators-phase7_2-candidate-v1`.
- Running category mapping: `financial-threat-categories-v1`.
- All eight protected artifact checksums matched their Phase 9 freeze values.

## Authenticated administrator workflow

A randomly generated temporary validation account was created inside the deployed backend/database network. Login and the `me`, `overview`, `risk`, `categories`, `performance`, `system-health` and `feedback` routes returned HTTP 200. Logout returned 200, and post-logout `me` returned HTTP 401. The account was then deactivated and its session revoked. No credentials or tokens were disclosed.

The separate test PostgreSQL endpoint `127.0.0.1:55432` was unavailable. The live database was not used for destructive integration tests.

## Benchmark artifacts

- `phase10_1_results.csv`
- `phase10_1_raw_requests.csv`
- `phase10_1_results_summary.json`
- `phase10_1_p95_latency.png`
- `phase10_1_throughput.png`
- `phase10_1_error_rate.png`
- `phase10_1_cpu.png`
- `phase10_1_memory.png`
- `phase10_1_summary.pdf`

## Result summary

| Concurrent clients | Requests | Successful | Failed | Error | Timeout | Throughput (RPS) | Mean HTTP (ms) | P50 (ms) | P95 (ms) | P99 (ms) | Max (ms) |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 60 | 60 | 0 | 0% | 0 | 55.15 | 17.84 | 13.73 | 36.42 | 44.84 | 71.27 |
| 5 | 300 | 300 | 0 | 0% | 0 | 105.15 | 45.86 | 44.81 | 65.73 | 76.14 | 86.93 |
| 10 | 200 | 200 | 0 | 0% | 0 | 98.49 | 99.68 | 97.69 | 143.14 | 158.43 | 168.23 |

The 10-client row is the first repetition only because the 90% CPU stop condition triggered. HTTP P95 remained below the contextual 1-second target at all tested levels, but this does not verify exact NFR-02 in the original Colab CPU environment.

## Persistence and monitoring

All measured and warm-up requests reported stored persistence; zero persistence failures occurred. No capacity-exceeded, request-budget-exceeded, timeout or persistence-failure warning matched the post-benchmark backend logs.

The warm-up and measured workload added 580 selected-policy derived records. The live database now has 677 analysis records: 13 original Phase 4 records and 664 selected Phase 7.2 records. The benchmark did not remove or reset the PostgreSQL volume.
