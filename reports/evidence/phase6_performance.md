# Phase 6 Persistence Performance Comparison

## Method and boundary

The local comparison used PostgreSQL 16.13 and the actual FastAPI analysis service through Python `TestClient`. Each mode had one warm-up request and 20 measured, sequential fictional short bank-notification inputs without URLs. The persistence-enabled mode performed a PostgreSQL write per measured request; 21 temporary rows (20 measurements plus warm-up) were removed after the run.

Reported latency is caller-observed wall time around the in-process ASGI request. It includes validation, inference, PostgreSQL persistence when enabled, response serialization and `TestClient` overhead, but excludes TCP/network transport and process cold start. This is a small persistence-overhead diagnostic, not the 200-request acceptance workload, production load test or capacity claim.

## Results

| Persistence mode | Requests | Median (ms) | P95 (ms) | P99 (ms) | HTTP errors |
|---|---:|---:|---:|---:|---:|
| Disabled | 20 | 3.77 | 4.51 | 5.05 | 0 |
| Enabled | 20 | 7.22 | 8.12 | 8.24 | 0 |

The observed median difference was approximately 3.45 ms for this run. Percentiles from 20 requests are unstable and should not be interpreted as an SLA.

## Machine and software

- Windows 10 build `10.0.26300`, Python 3.10.11.
- Intel64 Family 6 Model 158 Stepping 13 processor; 12 logical CPUs.
- Installed RAM: 34,064,781,312 bytes (~31.7 GiB).
- PostgreSQL 16.13, FastAPI 0.115.12.
- Benchmark-process CPU time: 2.33 seconds; sampled peak RSS: 232,312,832 bytes (~221.5 MiB).

Machine-readable measurements are in `reports/phase6/database_persistence_benchmark.csv` and `.json`; the chart is provided as PNG and PDF.
