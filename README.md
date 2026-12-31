# FinGuard AI

FinGuard AI is an MSc engineering prototype for SMS financial-fraud risk assessment. It retains the original SMS spam classification pipeline and extends it into a defensive, explainable decision-support system. The repository has completed **Phase 2A research, Phase 2B data engineering, Phase 2C data-quality correction and Phase 3 historical SMS classification experiments**.

## Purpose

The prototype analyses suspicious SMS messages, classifies historical SMS spam, identifies financial cybersecurity indicators and static URL structure, and presents the backend's evidence-linked risk assessment with protective recommendations.

FinGuard AI is not a production banking security platform. It must not claim definitive confirmation of message authenticity or guarantee fraud prevention.

## Repository status

- Implemented: Phase 1/1.1 foundation and review corrections; Phase 2A source manifest and acquisition evidence; Phase 2B privacy-preserving preparation, external cohorts, synthetic scenarios, leakage checks and frozen UCI splits.
- Acquired locally for inspection: UCI SMS Spam Collection and the IMC25 Smishing artifact. Raw files remain ignored by Git.
- Deferred: the 2024 SMS Phishing Dataset because the scope of its repository MIT licence over raw messages and destination-number data is unclear.
- Phase 3 complete: nine grouped-CV TF-IDF configurations and a majority baseline were compared; the validation-locked classifier has a frozen historical test evaluation. Contemporary cohort predictions remain descriptive because label compatibility is unresolved.
- Phase 4/4.1 complete at the development boundary: configuration-driven financial indicators, offline static URL analysis, deterministic hybrid risk, Logistic Regression explanations and development-only synthetic evaluation are implemented. Phase 4.1 preserves baseline evidence, adds a separate supplementary benign challenge set and refines context/uncertainty handling.
- Phase 5 backend implemented as a local FastAPI prototype: `/`, `/health`, `/ready`, `POST /api/v1/analyse`, `/api/v1/model/info` and `/api/v1/risk/info`. Phase 6 adds local PostgreSQL persistence of derived analysis metadata, model provenance and capability-authorised structured feedback.
- Phase 7 frontend implemented at the local prototype boundary: responsive React/TypeScript pages, the actual analysis/model/risk/health/readiness/feedback API contracts, accessible risk and explanation display, and fictional end-to-end demonstrations against the local database. The frontend permits only loopback API targets. Phase 8 administrator login/review/metrics and Phase 10 Docker deployment are implemented and live-verified; see the phase evidence and deployment guide.
- Phase 3 results measure historical SMS spam classification only; they do not establish financial-fraud detection performance.
- Formal academic approval remains unconfirmed; exact original Part 1 requirements still need extraction from the submitted report.
- Phase 7.1 official-dataset acquisition was blocked by Mendeley/S3 delivery failures; no payload-derived findings or external-data tuning were used.
- Phase 7.2 selected a separately versioned refined risk configuration from development-only evidence: 54/60 exact agreement, zero high-risk under-escalation and 20/20 supplementary agreement. The historical model, 0.5 threshold, frozen UCI test and 40 held-out scenarios remain unchanged.
- Phase 7.3 adds a presentation-only, multi-label financial threat category layer derived from existing matched indicators. It is optional in the analysis API, is rendered in the customer results page and does not change risk, spam, recommendation or model-explanation outputs.
- Phase 8 adds a loopback-only administrator dashboard, PBKDF2-protected login, revocable bearer sessions, PostgreSQL monitoring aggregates and structured feedback review. It does not retrain models or alter historical/risk artifacts.
- Phase 9 freezes and runs independent held-out synthetic evaluation. The actual held-out result is reported without tuning: refined hybrid 19/40, original hybrid 19/40 and rules-only 21/40. Real-world fraud and participant validation remain outside the evidence.
- Phase 9.1 audits the ten original Part 1 requirements. The actual result is 4 PASS, 6 PARTIALLY_VERIFIED, 0 FAIL and 0 NOT_VERIFIED; missing original-fixture, Colab, human-participant and formal governance evidence remains explicit.
- Phase 10 Docker Compose deployment for FastAPI, React, PostgreSQL and migrations is live-verified. The runtime loads the frozen Phase 7.2 risk and indicator configurations and Phase 7.3 threat-category mapping. All 60 controlled Phase 7.2 development fixtures matched between the local service and container; all eight protected Phase 9 checksums match. Original Phase 4 and corrected Phase 7.2 latency/resource results, provenance-separated database records, workflows and limitations are recorded in `reports/evidence/phase10_validation.md` and `reports/evidence/phase10_deployment_equivalence.md`.
- Phase 10.1 is complete as a local Docker concurrency evaluation. It tested 1, 5 and 10 clients using 60 controlled development fixtures, with 20 requests per client and 3 repetitions where permitted. It stopped at 10 clients after the backend CPU stop threshold was reached. Throughput was 55.15/105.15/98.49 RPS and P95 HTTP latency was 36.42/65.73/143.14 ms at 1/5/10 clients. No failures or timeouts occurred. Results, CSV/JSON/PNG/PDF evidence and limitations are under `reports/phase10_1/`. This is local Docker evidence, not exact Colab NFR-02 verification or production capacity evidence.
- Phase 10.2 is complete as controlled local failure/recovery and security verification. It verified database degradation/recovery, isolated required-persistence and invalid-model behavior, backend restart, session revocation, login rate limiting, payload handling and privacy boundaries. The evidence is under `reports/phase10_2/`; no formal production security certification is claimed.
- Phase 11 finalizes reproducibility and submission readiness. It verified a fresh Python environment and Node lockfile, Docker builds, migration lifecycle on a separate non-superuser PostgreSQL test role, 52 backend and 15 frontend tests, DVC/MLflow status and the unchanged ten-requirement matrix. Evidence is under `reports/phase11/`; no authorised commit or submission ZIP was created.
- The application is loopback-only at `http://127.0.0.1:8080`. Provision an administrator securely with `docker compose -f compose.yaml exec backend python scripts/provision_admin.py` from `FinGuard-AI`; it prompts interactively and does not take credentials as arguments. Phase 11 is complete; no later phase was started.

## Technology direction

- React and TypeScript frontend
- Python and FastAPI backend
- PostgreSQL with SQLAlchemy and Alembic
- Scikit-learn, Pandas, NumPy and TF-IDF
- DVC and MLflow
- Docker and Docker Compose
- Pytest and frontend/end-to-end testing

## Repository layout

See the project directory tree in the Phase 1 evidence summary. The Phase 3 model-training, validation, locked-test and inference-preprocessing modules, Phase 4 risk service, Phase 5 API, Phase 6 local persistence boundary, Phase 7 frontend, Phase 8 administrator workflows and Phase 10 Docker deployment are implemented and verified at the local prototype boundary.

## Getting started

The data and Phase 3 tooling use Python 3.10+ and the pinned dependencies in `requirements-ml.txt`. Create the project-local environment and install those dependencies with:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-ml.txt
.\.venv\Scripts\Activate.ps1
```

For the backend, install the pinned API/database dependencies and start the local service:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-backend.txt
.\.venv\Scripts\python.exe -m pip install -r requirements-database.txt
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

For an isolated local PostgreSQL setup, run `.\scripts\setup_local_postgres.ps1`, then apply the schema with `.\.venv\Scripts\python.exe -m alembic upgrade head`. The setup stores generated local credentials only in the ignored `.env`; do not copy that file into reports or source control. The API binds to loopback by default. Open Swagger UI at `http://127.0.0.1:8000/docs` in local development.

Run backend tests with `.\.venv\Scripts\python.exe -m pytest backend\tests -q`; PostgreSQL integration tests use the separate `TEST_DATABASE_URL` database after applying migrations. Check/replay migrations on that disposable database with `.\.venv\Scripts\python.exe scripts\verify_postgres_migrations.py`. Run the applicable full project tests with `.\.venv\Scripts\python.exe -m pytest -q`. Use `.\.venv\Scripts\python.exe scripts\run_api_demonstrations.py`, `scripts\run_database_demonstrations.py`, `scripts\benchmark_api.py` and `scripts\benchmark_database_persistence.py` for fictional examples and local measurements. The retention command is dry-run by default; deletion requires `--apply` and `ALLOW_RETENTION_DELETION=true`. See `docs/api_contracts.md`, `docs/database_er_diagram.md` and `database/monitoring.sql`. The API does not persist SMS text or contact embedded URLs.

To verify the locked API model and risk artifacts without training, run `.\.venv\Scripts\python.exe -m pytest backend\tests\test_api.py::test_runtime_loads_model_and_risk_once -q`.

Run the Phase 3 training and locked evaluation stages with `dvc repro train_phase3 evaluate_phase3_test`. Training reads only the frozen train and validation partitions; the evaluation stage verifies the model lock and frozen test checksum before opening the test data. See `docs/evaluation_plan.md` and `reports/evidence/phase3_validation.md` for results and limitations.

## Frontend development

Use Node.js **24.14.0** and npm **11.9.0** (the versions used for Phase 7 validation). In PowerShell, install the locked dependencies and start the loopback-only frontend:

```powershell
Set-Location .\frontend
npm ci
npm run dev
```

The frontend is available at `http://127.0.0.1:5173`; the API defaults to `http://127.0.0.1:8000`. If a different local API port is used, set `VITE_API_BASE_URL` to a loopback URL before starting Vite. Non-loopback API targets are rejected so SMS text cannot be sent to an external service. Vite `VITE_*` values are public browser configuration and must never contain secrets.

Run frontend checks from `frontend\`:

```powershell
npm test
npm run lint
npm run build
```

Start the database with `.\scripts\setup_local_postgres.ps1` (it reuses the existing local cluster), apply/verify the existing Alembic schema as required, then start FastAPI with:

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

The default backend CORS allowlist includes the local Vite origin. Use only fictional SMS for demonstrations. See `reports/evidence/phase7_validation.md` for verified endpoints, limitations and test evidence.

See `docs/data_strategy.md` and `data/manifests/dataset_sources.json` for source rights, acquisition status and privacy limits. Do not commit raw data or configure a DVC remote without an approved rights review.

## Academic context

- Academic title: Design, Development and Evaluation of a Reliable and Explainable AI-Based SMS Financial Fraud Detection and Risk Assessment System
- Academic level: MSc Data Science, Level 7
- Module: CMPL044 AI Systems Engineering
- Assessment: Part 2 — Project Artefact and Technical Evaluation
- Submission deadline: 5 January 2027 at 14:00

## Git identity

Before the first meaningful commit, configure the university email and a full name:

```text
git config user.name "Student Full Name"
git config user.email "university-email@domain.ac.uk"
git config --show-origin --get user.name
git config --show-origin --get user.email
```

Do not use personal or unauthorised email addresses for assessment contributions.

