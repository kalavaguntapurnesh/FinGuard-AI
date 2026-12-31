# Phase 10.2 Failure Recovery Report

## Summary

| Experiment | Failure condition | Expected | Actual | Detection | Recovery | Data integrity | Status |
|---|---|---|---|---:|---:|---|---|
| Database unavailability | PostgreSQL container stopped | Liveness alive; readiness degraded; safe best-effort analysis | Health 200; readiness degraded; analysis 200 with persistence unavailable | 2.020 s initial probe timeout | 5.82 s PostgreSQL healthy | Existing records preserved | PASS |
| Required persistence isolation | Unreachable DB with required policy | 503 readiness/analysis | 503 not-ready and 503 persistence unavailable | 5.120 s | Not applicable; isolated instance stopped | No data written | PASS |
| Invalid model isolation | Invalid model path | 503 readiness/analysis; no fabricated prediction | Health 200; ready 503; analysis 503 unavailable | 13.90 s startup/readiness window | 69.32 ms ready after correct settings; process recovery timing separate | Frozen model unchanged | PASS |
| Backend interruption | Backend container stopped/recreated | Detect, return ready and persist next analysis | Detected in 3314.82 ms; ready in 4.79 s; stored analysis | 3314.82 ms | 4790 ms | Previous records retained | PASS |

## Database recovery

Stopping PostgreSQL did not delete or alter the named volume. `/health` stayed available because liveness is independent of database connectivity. `/ready` moved to degraded instead of ready. The customer analysis endpoint continued in best-effort mode and clearly reported `persistence_status: unavailable`.

The first 2-second probe timed out, while the backend's 5-second database connection timeout allowed readiness and analysis to return degraded after 2.79 seconds. PostgreSQL restoration was detected and healthy in 5.82 seconds. A subsequent analysis returned HTTP 200 and persisted.

## Model recovery

The invalid model path was never pointed at or substituted for the frozen model. The isolated instance caught startup loader failure and remained a liveness-only process, without predictions or fabricated success. Restoring the trusted path in the isolated process returned readiness and a real analysis.

## Service recovery

No runtime setting or database volume was changed for the backend recreate. PostgreSQL remained running until the separate database experiment. The frontend detected backend unavailability and the recreated backend recovered to `/ready` before the next analysis.

## Repeat and limitation boundary

The database interruption was measured once, the service interruption once, and repeated security tests were run against live HTTP behavior. These are sufficient controlled local evidence, not a reliability sample or failover certification. Sustained or repeated outage testing was not performed.
