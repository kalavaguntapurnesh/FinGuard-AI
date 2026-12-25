# Phase 6 Validation Evidence

## Scope and implementation boundary

Phase 6 adds a local PostgreSQL persistence boundary for derived analysis metadata, exact model/risk provenance, consent-gated structured feedback, hashed short-lived feedback capabilities, application-level audit events, migrations and retention. Administrator authentication/review/metrics endpoints, frontend work and Docker deployment are not implemented. No raw SMS, URL, credentials, PINs, OTPs, or free-text feedback are stored.

## Checks performed and results

| Check | Actual result |
|---|---|
| Full project tests | **89 passed**. The run emitted 31 third-party deprecation warnings from Starlette, MLflow, Matplotlib and PyParsing; no project test failed. The loopback URL validation test also passed after a final test-fixture-only cleanup. |
| Installed versions | Python 3.10.11, pytest 8.3.4, SQLAlchemy 2.0.59, Alembic 1.20.1, Psycopg 3.2.9, FastAPI 0.115.12. |
| Dependency consistency | `pip check`: **No broken requirements found**. |
| PostgreSQL | PostgreSQL 16.13; `finguard_dev` and `finguard_test`; both bound to loopback and at Alembic head `20261225_0002`. App role is not superuser and has neither database-creation nor role-creation privilege. The isolated service was stopped after validation; its ignored local volume is retained. |
| Migration lifecycle | Development upgrade succeeded. The separate test database completed fresh upgrade, downgrade to base and re-upgrade. `alembic check`: **No new upgrade operations detected**. |
| Persistence/privacy | API tests verified derived-only persistence, digest-only capability storage, consent, feedback uniqueness, transaction rollback, concurrency, outage behavior and schema constraints. Demo evidence contains 2 fictional cases, no exact input messages, and no capability token. |
| Monitoring and retention | All 5 aggregate SQL monitoring queries executed. Development dry-run reported 0 expired analyses, feedback rows and audit events. `--apply` was blocked while deletion was disabled. Test-only retention dry-run/apply removed only synthetic expired rows in `finguard_test`. |
| Persistence benchmark | 20 requests/mode, one sequential client, zero HTTP errors; output CSV/JSON/PNG/PDF present. See `phase6_performance.md`; these are small in-process measurements, not acceptance/capacity results. |
| DVC | `dvc status`: **Data and pipelines are up to date**. `dvc remote list`: no remote configured. No `dvc repro` was run. |
| Git ignore | `.env`, raw datasets, processed payloads, phase-3 model artifacts and database volumes are ignored. `.env.example`, `.gitkeep` markers, DVC sidecars, dataset manifests and `dvc.lock` are not ignored. No force-add was used. |
| Credentials | Workspace scan found **0 non-placeholder credential/token matches** outside ignored local files. The actual `.env` and PostgreSQL volume remain ignored. |
| Model/data integrity | Locked model, risk configuration and frozen historical test SHA-256 values remain unchanged: `c4ecdb4a09a260c74819baea567d145118a639e3756c3b0de151c1f7c46fce6d`, `c1ce7bad69113ff982c4d095d97e4af9ccb72f4a276f53324fcd419479ba2a20`, and `10dd4462990e51d128311c06dc77f8c1ebf22105038e0b266c1f5614c7913c84`. |
| Training boundary | No model training, TF-IDF fitting, threshold tuning, dataset download, or `dvc repro` occurred. Tests and demonstrations only loaded the locked model for inference. |

## Git layout

The FinGuard-AI Git root is the project directory; the branch is `master` and there are no commits yet. Five pre-existing staged additions for DVC configuration and raw-data DVC pointers were preserved. Phase 6 source, documentation and evidence remain unstaged/untracked with the rest of the uncommitted project scaffold. No commit, remote or push was created.

## Remaining blockers and limits

- No formal academic approval or independent privacy/security review is claimed.
- No authenticated administrator routes, feedback review workflow, metrics API/dashboard, frontend or Docker deployment exists.
- The local prototype is not approved for public exposure or production banking use; backup/recovery and production secret management are unverified.
- Audit append-only behavior is enforced only by ORM hooks and is not tamper-proof against privileged database access.
- Feedback is unverified until a human review workflow exists and must not be used as fraud ground truth or for automatic retraining.

Phase 6 validation is complete at the local prototype boundary. **Phase 7 has not started.**
