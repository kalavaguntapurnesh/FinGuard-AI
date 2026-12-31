# Phase 11 Validation

## Phase 11 acceptance decision

**CONDITIONALLY READY FOR SUBMISSION.**

The reproducible academic artefact is complete at the documented local boundary. Exact original Part 1 acceptance evidence remains partially verified because the original Colab environment and original predefined fixture corpus are unavailable. No criterion was changed or forced to PASS.

## Fresh installation

- Fresh Python virtual environment: `C:\Users\Hemanth\.copilot\session-state\e7c20353-d3ec-47f1-9270-37ecc3585b09\files\phase11_fresh_venv`.
- Pinned backend/database requirements installed successfully.
- Fresh `pip check`: no broken requirements.
- Frontend `npm ci`: 292 packages installed.
- Frontend tests: 15 passed.
- Docker Compose configuration validation: passed.
- Docker backend and frontend builds: passed.
- Node production dependency audit: zero production vulnerabilities.
- Frozen model and Phase 7.2/7.3 configuration artifacts remained unchanged.

## Isolated PostgreSQL test environment

- Test server: Docker container `finguard-phase11-test`, loopback port `55433`, database `finguard_test`.
- Main PostgreSQL named volume and live database were not modified or deleted.
- Alembic upgrade, downgrade and re-upgrade passed.
- Migration lifecycle also verified required privacy tables, foreign keys and absence of prohibited raw-content columns.
- A separate non-superuser `finguard_phase11_app` role was used for integration tests.
- Backend suite in the fresh environment: 52 passed.
- PostgreSQL/admin/retention suite: 23 passed.

## Docker application

- Live application: `http://127.0.0.1:8080`.
- PostgreSQL, backend and frontend remained running and healthy after Phase 11 checks.
- `/health`: alive.
- `/ready`: ready with model, risk, database and persistence available.
- Running risk: `phase7_2-refined-risk-v1`.
- Running indicator catalogue: `financial-indicators-phase7_2-candidate-v1`.
- Running category mapping: `financial-threat-categories-v1`.

## Automated test outcome

| Suite | Result |
|---|---:|
| Fresh backend suite | 52 passed |
| Frontend suite | 15 passed |
| PostgreSQL/admin/retention isolated suite | 23 passed |
| Phase 10.2 API suite | 29 passed |
| `pip check` | pass |
| Docker Compose config | pass |
| Docker backend/frontend build | pass |
| `git diff --check` | pass |

## DVC and MLflow

DVC 3.59.0 status ran successfully:

- `generate_eda`: `reports/tables` modified.
- `phase4_development_evaluation`: four implementation dependencies changed:
  `ml/fraud_indicators/detector.py`, `ml/risk_engine/risk_engine.py`,
  `ml/risk_engine/recommendations.py`, `ml/risk_engine/analysis_service.py`.
- `phase4_1_development_validation`: the same four dependencies changed and `reports/phase4_1` is modified.

The stale status affects historical Phase 4/4.1 generated evidence only. It does not indicate changes to the frozen model, held-out protocol, Phase 9 outputs or Phase 7.2/7.3 configurations. `dvc.lock` was not overwritten.

MLflow local tracking is valid: 177 run records across two experiments:

- `phase3-historical-development`: 174 runs.
- `phase3-locked-evaluation`: 3 runs.

The model lock and metadata identify Logistic Regression, character TF-IDF, threshold 0.5 and frozen model SHA-256 `c4ecdb4a09a260c74819baea567d145118a639e3756c3b0de151c1f7c46fce6d`.

## Protected artifacts

All eight protected Phase 9 checksums matched at final validation:

| Artifact | SHA-256 |
|---|---|
| Historical model | `c4ecdb4a09a260c74819baea567d145118a639e3756c3b0de151c1f7c46fce6d` |
| Frozen historical test | `10dd4462990e51d128311c06dc77f8c1ebf22105038e0b266c1f5614c7913c84` |
| Original indicator catalogue | `f5abcc0c8d9c32f4954e955a20fd425b524ca8c3f446e227db2414a58a789b6d` |
| Original risk configuration | `c1ce7bad69113ff982c4d095d97e4af9ccb72f4a276f53324fcd419479ba2a20` |
| Phase 7.2 candidate indicators | `7ef5f08b94051db448052599ced856b8bb945d51f40d305be03c0069f512b094` |
| Phase 7.2 refined risk | `cb88aa809f0d889ecafd9a37e47cc00e4b1aa3adba7769b068872f26af2a818b` |
| Synthetic scenario dataset | `36bed6d371b738c9cb3e3b0fe83d2f3f54d13624d5d7b738e0c012729dc755a1` |
| Phase 7.3 category mapping | `4a23c0d02828945113c41c6b6e2bc10e42bf03985da96cee7d0c1becf0beaa14` |
