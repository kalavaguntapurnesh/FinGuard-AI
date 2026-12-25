# Phase 6 Operational Evidence

## Readiness and failure behavior

- `/health` remains a liveness-only check.
- `/ready` reports model, risk engine, database and persistence separately. Best-effort persistence outage is represented as HTTP 200 `degraded`; required-persistence outage or core model/risk failure returns HTTP 503 `not_ready`.
- PostgreSQL outage integration cases confirmed best-effort analysis returns `persistence_status=unavailable` without an `analysis_id` or capability, while required persistence returns 503.
- The application does not expose administrator login, feedback review, or administrator metrics routes.

## Monitoring and retention

- All five statements in `database/monitoring.sql` executed against `finguard_dev`: analysis/latency summary, risk distributions by provenance, feedback review workload, capability-expiry counts, and table sizes. The queries return aggregates only and do not select message/URL content.
- The development retention command ran in dry-run mode at the 30-day cutoff and reported zero expired analyses, feedback rows and audit events. No development rows were deleted.
- Running the command with `--apply` while `ALLOW_RETENTION_DELETION=false` exited with code 1 and the expected safety-gate message.
- PostgreSQL test coverage exercised dry-run and apply logic using only disposable test rows in `finguard_test`.

## Limits

The SQL queries are operator-run diagnostics, not a dashboard or an authenticated metrics API. Request/error telemetry remains privacy-safe application logging. No Docker database deployment, remote storage, alerting, backup/recovery run, or production service-level objective has been verified in Phase 6.
