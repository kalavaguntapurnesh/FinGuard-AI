-- Aggregate-only operational queries. Do not add message or URL content.

-- Analysis volume and response-time summaries over the most recent day.
SELECT
    count(*) AS analysis_count,
    percentile_cont(0.50) WITHIN GROUP (ORDER BY processing_duration_ms) AS p50_analysis_ms,
    percentile_cont(0.95) WITHIN GROUP (ORDER BY processing_duration_ms) AS p95_analysis_ms,
    percentile_cont(0.99) WITHIN GROUP (ORDER BY processing_duration_ms) AS p99_analysis_ms
FROM analysis_records
WHERE created_at >= now() - interval '1 day';

-- Risk outcomes by model/risk provenance over the most recent seven days.
SELECT
    model_version_id,
    risk_configuration_version,
    risk_level,
    count(*) AS analysis_count
FROM analysis_records
WHERE created_at >= now() - interval '7 days'
GROUP BY model_version_id, risk_configuration_version, risk_level
ORDER BY analysis_count DESC;

-- Structured feedback workload; feedback is unverified and not a training label.
SELECT
    review_status,
    feedback_type,
    count(*) AS feedback_count,
    min(created_at) AS oldest_created_at
FROM feedback_records
WHERE created_at >= now() - interval '30 days'
GROUP BY review_status, feedback_type
ORDER BY review_status, feedback_type;

-- Availability of persisted evidence and capability expiry, without token values.
SELECT
    count(*) FILTER (WHERE feedback_capability_digest IS NOT NULL) AS capabilities_issued,
    count(*) FILTER (
        WHERE feedback_capability_digest IS NOT NULL
          AND feedback_capability_expires_at <= now()
    ) AS expired_capabilities,
    count(*) FILTER (WHERE feedback_capability_digest IS NULL) AS capabilityless_records
FROM analysis_records
WHERE created_at >= now() - interval '30 days';

-- Database footprint by application table.
SELECT
    relname AS table_name,
    pg_size_pretty(pg_total_relation_size(relid)) AS total_size
FROM pg_catalog.pg_statio_user_tables
WHERE schemaname = current_schema()
  AND relname IN (
      'analysis_records', 'feedback_records', 'audit_events',
      'model_versions', 'admin_users'
  )
ORDER BY pg_total_relation_size(relid) DESC;
