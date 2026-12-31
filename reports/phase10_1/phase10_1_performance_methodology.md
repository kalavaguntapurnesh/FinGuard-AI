# Phase 10.1 Performance Methodology

## Scope

Phase 10.1 evaluates the existing Docker deployment at `http://127.0.0.1:8080` using fictional development fixtures only. It does not alter the model, thresholds, risk configuration, indicators, category mapping or Phase 9 results.

## Pre-benchmark controls

1. All eight Phase 9 protected SHA-256 checksums passed.
2. `/api/v1/model/info` reported the locked historical Logistic Regression model.
3. `/api/v1/risk/info` reported `phase7_2-refined-risk-v1`.
4. `/health` and `/ready` returned alive and ready with model, risk, database and persistence available.
5. A temporary administrator was provisioned in the deployed database, logged in, exercised protected routes, logged out and was deactivated; post-logout access returned HTTP 401.
6. The separate test PostgreSQL endpoint at `127.0.0.1:55432` was not reachable. It was not replaced with the live database for destructive integration tests.

## Workload

- Source: `data/synthetic/financial_scenarios.csv`.
- Partition: 60 development rows only.
- Held-out text and outcomes: not read or used.
- Composition: the same 60-fixture cyclic workload was used at every concurrency level.
- Requests per client: 20 sequential `/api/v1/analyse` POST requests.
- Warm-up: 20 analysis requests before measured repetitions.
- Repetitions: 3 for a level that passes its stop conditions.
- HTTP timeout: 5 seconds per request.
- Stop conditions:
  - stop if a repetition error rate reaches 20%;
  - stop if backend or PostgreSQL CPU reaches 90%;
  - stop for sustained service failure or observed excessive resource consumption.
- Concurrent client levels requested: 1, 5, 10, 25 and 50.
- Levels safely tested: 1, 5 and 10. The matrix stopped at 10 when backend CPU reached 122.81% in the first repetition. Levels 25 and 50 were not attempted.

## Measurements

- HTTP duration is wall-clock time for the loopback frontend/Nginx request to return.
- Internal inference duration is the API response `processing_duration_ms`, as reported by the backend.
- Browser-observed latency was not included in the concurrent load matrix. No browser timing claim is made.
- P50, P95 and P99 use nearest-response quantiles across the repetition's actual HTTP durations.
- Persistence success is counted from `persistence_status == "stored"` in successful responses.
- Resource utilization is sampled with `docker stats --no-stream --format "{{json .}}"` during each repetition.
- Docker CPU values can exceed 100% when a container uses multiple cores; this is Docker/Windows container reporting, not a percentage of a single core.

## Runtime and hardware

- Host: Windows 11 Pro 10.0.26300.
- CPU: Intel Core i7-9850H, 12 logical processors.
- RAM: 31.73 GiB physical memory.
- Docker Desktop 4.102.0, Docker Engine/Client 29.10.1, Compose v5.8.1.
- PostgreSQL 16.11.
- Backend: Python 3.10.11, FastAPI 0.115.12, SQLAlchemy 2.0.59, psycopg 3.2.9.
- Backend: one Uvicorn process, no explicit worker count in Compose.
- No Docker CPU or memory limit was configured for backend or PostgreSQL.
- The frontend published only loopback port 8080.

## Persistence boundary

The benchmark used the existing named-volume deployment database. It is identified in evidence as a synthetic operational workload. The warm-up and measured requests added 580 selected-policy derived records; no SMS text or URL was persisted. The PostgreSQL volume was not removed and no benchmark database reset was performed.
