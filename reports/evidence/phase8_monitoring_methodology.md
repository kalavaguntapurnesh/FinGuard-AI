# Phase 8 Monitoring Methodology

## Persisted analysis latency

Source: `analysis_records.processing_duration_ms`.

Scope: successfully persisted analyses within the selected UTC time range.
Unit: milliseconds.
Metrics: count, mean, median, P95 and maximum.

These are internal analysis-processing durations, not browser-observed or backend HTTP request latency.

## HTTP telemetry

Source: process-local middleware counters.

Scope: HTTP requests observed by the current FastAPI process.
The counters reset on restart. Status counts, success/failure counts and average, median, P95 and maximum request durations are reported. This is not a production-scale or persistent workload record.

## Monitoring thresholds

- Analysis P95 above 1000 ms with at least 20 persisted observations: performance warning.
- HTTP error rate above 5% with at least 20 requests: operational warning.
- Model unavailable: critical warning.
- Database unavailable: critical warning.
- Fewer than 20 observations: insufficient-evidence warning.

Thresholds are engineering policy choices, not experimentally established production limits.
