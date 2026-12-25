# Phase 6 PostgreSQL Integration Evidence

## Environment and schema

- PostgreSQL **16.13** ran on `127.0.0.1:55432`.
- Separate databases were used: `finguard_dev` and `finguard_test`.
- Both databases use the local `finguard_app` role; direct PostgreSQL inspection confirmed `rolsuper=false`, `rolcreatedb=false`, and `rolcreaterole=false`.
- The server reports `listen_addresses=127.0.0.1`.
- Both databases are at Alembic revision `20261225_0002`.
- Development schema upgrade completed. The separate test database completed upgrade to head, downgrade to base, and re-upgrade to head. The migration verification checked required tables, feedback foreign/unique constraints, explicit consent storage, and absence of raw message/URL columns.
- `alembic check` against the development database reported **No new upgrade operations detected**.
- Application startup uses migrations and does not call `Base.metadata.create_all`.

## Integration behavior exercised

PostgreSQL tests cover schema/provenance, analysis metadata persistence, privacy-safe derived fields, one-time capability digest storage, token redaction from model representations/logs, explicit consent, feedback status and audit transaction, invalid/expired/duplicate/concurrent capability submissions, malformed non-ASCII capability validation, constrained data rejection, transaction rollback, ORM audit immutability guards, concurrent analyses, and database outage/readiness behavior.

Best-effort persistence remains available with a degraded readiness state when PostgreSQL is unavailable; required persistence returns HTTP 503 and does not produce a success-shaped result. Feedback submission returns 202 only for a valid consented capability; invalid/expired capabilities are rejected and concurrent duplicate submissions resolve to one accepted request and one conflict.

The retention integration test uses only `finguard_test`: dry-run reports one expired analysis, its feedback, and its audit event without deleting them; explicit application then removes those test rows in child-before-parent order. No destructive migration or cleanup operation was run against `finguard_dev`.

## Scope limits

The administrator table is schema preparation only. No login, review, or administrator metrics route is implemented. Audit update/delete protection is enforced by ORM hooks only; privileged SQL can alter rows. PostgreSQL is local and loopback-only; no external storage or remote database is configured.
