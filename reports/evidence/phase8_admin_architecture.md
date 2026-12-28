# Phase 8 Administrator Architecture

Phase 8 reuses the existing FastAPI, SQLAlchemy, PostgreSQL and React architecture.

## Authentication

- PBKDF2-SHA256 password hashing with 600,000 iterations.
- Opaque bearer session tokens stored only by digest in PostgreSQL.
- Configurable 480-minute default session lifetime.
- Logout revokes the server-side session.
- Failed login attempts are limited in process memory.
- Administrative routes require bearer authentication and an active administrator/reviewer account.

## Dashboard

The dashboard reads persisted `analysis_records`, `feedback_records`, model provenance and process-local HTTP telemetry. It presents risk, spam, category, latency, health and feedback views without exposing raw messages or URLs.

## Database extensions

Revision `20261228_0003` adds:

- `admin_sessions`
- `analysis_records.threat_category_ids`
- `analysis_records.threat_category_mapping_version`
- expanded feedback review statuses

The existing `audit_events` table receives structured feedback-review audit entries.
