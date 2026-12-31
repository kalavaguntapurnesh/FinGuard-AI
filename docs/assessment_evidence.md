# Assessment Evidence Plan

This plan maps evidence to the assessment criteria. Evidence fields remain **Pending** or **Proposed** until later work produces verified artefacts.

| Criterion | Evidence to produce | Location | Status |
|---|---|---|---|
| Artefact Overview and Implementation (20) | Architecture, runnable backend/frontend, demonstration | README, app, reports/evidence | Proposed |
| Data, Methodology and Reproducibility (20) | Manifests, cleaning evidence, pinned environment, grouped-CV experiments, model lock and checksums | data, experiments, models, reports/phase3 | Phase 3 historical SMS experiment complete |
| Verification, Validation and Experimental Results (30) | Automated tests, validation comparison, locked test metrics, uncertainty and limitations | tests, reports/phase3, reports/evidence | Phase 3 historical SMS experiment complete |
| Deployment, Scalability, Monitoring and Responsible AI (20) | Docker deployment, performance, monitoring and privacy evidence | deployment, monitoring | Phase 10 live deployment verified; Phase 10.1 local 1/5/10-client evidence complete; production capacity remains limited |
| Critical Reflection (10) | Limitations, reliability analysis and improvements | Report and risk register | Proposed |

## Phase 2B evidence status

- Cleaning and split evidence: `reports/evidence/data_cleaning_report.md`, `reports/evidence/dataset_split_report.md`.
- Leakage evidence: `reports/evidence/leakage_prevention_report.md`.
- Aggregate EDA evidence: `reports/evidence/eda_findings.md` and `reports/figures/`.
- Reproducible tooling: `scripts/prepare_datasets.py`, `scripts/generate_eda.py`, `ml/preprocessing/` and `dvc.yaml`.
- Test evidence: automated Phase 2B tests under `tests/`.
- Experimental metrics remain Pending; no model performance or threshold evidence was generated.

## Phase 2C evidence status

- Phase 2C validation: `reports/evidence/phase2c_validation.md`.
- Unified duplicate components, deduplicated external cohorts and corrected split manifests are present under `data/processed/` and `data/manifests/`.
- Synthetic development/test partitions and 60/40 counts are recorded in `data/synthetic/financial_scenarios.csv`.
- Structural URL features are implemented without network access.

## Phase 3 evidence status

- Primary historic SMS experiments: Multinomial Naive Bayes, Linear SVM and Logistic Regression with word-, character- and combined TF-IDF; grouped three-fold CV on train and validation-only comparison.
- Reproducible records: `configs/phase3_ml.yaml`, `models/phase3/locked_experiment.json`, local MLflow runs and the Phase 3 DVC stages.
- Evidence artefacts: `reports/evidence/model_training_report.md`, `reports/evidence/model_selection_report.md`, `reports/evidence/model_card.md`, `reports/evidence/model_evaluation_report.md`, plus aggregate tables and figures under `reports/phase3/`.
- Traceability includes ML-001 through ML-004, DR-003/DR-004 and REP-001. The test partition is evaluated only after locking the selected model and threshold.
- Contemporary cohort summaries are descriptive only; they do not establish banking fraud detection or label-compatible generalisation metrics.
- Participant validation, academic approval and source/privacy review remain outstanding; no human review is claimed.
- Final local verification: 27 automated tests passed; DVC reported `Data and pipelines are up to date`; no DVC remote is configured.
- Locked UCI test result: spam precision 0.9882, recall 0.9130, F1 0.9492, and FPR 0.0015 on 767 historical SMS records. Reproduction runs use the same locked configuration and do not feed test results back into selection. This is not a financial-fraud metric.

## Phase 4 evidence status

- Implementation: configuration-driven indicator catalogue, offline URL analysis, deterministic hybrid risk, recommendation service and JSON-serializable analysis interface.
- Explainability: actual character-TF-IDF feature contributions and Logistic Regression coefficient reconstruction; model explanations remain separate from financial risk evidence.
- Development protocol: 60 development scenarios used only; 40 held-out scenarios remain untouched and no held-out expected outcome or message was evaluated.
- Development evidence: exact risk agreement, ablation, matched indicators, recommendation coverage and component latency are reported under `reports/evidence/` and `reports/phase4/`.
- No financial-fraud ground-truth accuracy claim is made. Benign false-escalation and real-world generalisation remain unavailable pending approved labels and human review.

## Phase 5 evidence status

- Backend routes, actual model startup, schema/error handling, model/risk metadata, CORS and request-ID tests: `backend/tests/test_api.py` and Phase 5 validation report.
- OpenAPI export, fictional response-only demonstrations, integration/direct-service parity and local HTTP measurements: `reports/phase5/`.
- Phase 6 adds local PostgreSQL analysis metadata persistence, one-time feedback capabilities and structured feedback; schema migrations, retention utility, monitoring queries and PostgreSQL tests are recorded in Phase 6 evidence.
- Administrator authentication/review/metrics endpoints, frontend rendering, Docker database deployment and Phase 9 system evaluation remain pending.
- No production-readiness, verified financial-fraud detection or held-out-scenario result is claimed.

## Phase 7 evidence status

- Frontend architecture, design, test and local integration evidence: `reports/evidence/frontend_architecture_report.md`, `reports/evidence/ui_ux_design_report.md`, `reports/evidence/frontend_testing_report.md`, `reports/evidence/end_to_end_integration_report.md` and `reports/evidence/phase7_validation.md`.
- Actual screenshots of the overview, analysis/results, explanation, feedback, performance, pipeline, privacy and mobile layout are stored under `reports/phase7/screenshots/`; they use only fictional content and reveal no feedback capability.
- The frontend uses the actual local API and database, but functional demonstrations are not model/fraud evaluation, load testing, or production evidence.
- Administrator authentication/review/metrics remain Phase 8 work. Phase 9 comparative/system testing, Docker deployment, final report and submission preparation remain outstanding.
- The 40 held-out synthetic cases were not inspected or evaluated.

## Phase 7.2 evidence status

- Development-only error analysis, candidate indicator catalogue, candidate risk policy, ablation, confusion matrices and selection record are under `reports/phase7_2/` and `reports/evidence/phase7_2_*.md`.
- The selected candidate changed exact development agreement from 21/60 to 54/60, reduced high-risk under-escalation from 32/49 to 0/49 and improved supplementary agreement from 18/20 to 20/20.
- These values are authored-scenario development evidence, not real-world fraud accuracy.
- No historical model, threshold, UCI partition, frozen test or held-out scenario was changed or evaluated.

## Phase 8 evidence status

- Protected administrator login/logout/session and monitoring/feedback routes are implemented and tested.
- The dashboard uses persisted derived analysis, feedback, category and model metadata plus explicitly labelled process-local HTTP telemetry.
- Migration `20261228_0003` adds session revocation and derived category fields; migration lifecycle and PostgreSQL tests pass locally.
- A genuine loopback customer-analysis, feedback-review and administrator-dashboard workflow was demonstrated with fictional records.

## Phase 9 evidence status

- Protocol freeze and held-out first-access timestamp are recorded in `docs/phase9_evaluation_protocol.md` and `reports/evidence/phase9_pre_evaluation_freeze.json`.
- Exactly 40 held-out scenarios were evaluated after the freeze.
- Refined hybrid agreement was 19/40, original hybrid 19/40 and rules-only 21/40.
- The refined hybrid produced 3/7 high-risk under-escalation and 9/40 abstentions.
- Track A reuses the locked UCI test result; Track B remains descriptive and label-incompatible.
- No held-out result was used to retrain or tune any model or risk configuration.

## Phase 9.1 evidence status

- The ten original Part 1 requirements were audited with a ten-row requirements-to-results matrix.
- Actual status counts are 4 PASS, 6 PARTIALLY_VERIFIED, 0 FAIL and 0 NOT_VERIFIED.
- No original acceptance criterion or historical result was changed.
- Colab-environment P95 and human-participant decision-making evidence remain incomplete.

## Phase 7.3 evidence status

- A deterministic indicator-to-category mapping and customer-results section are implemented under `ml/risk_engine/threat_categories.py`, `configs/financial_threat_categories.yaml` and `frontend/src/components/AnalysisResults.tsx`.
- Development category evaluation reports 54/60 exact risk agreement, 20/20 supplementary agreement and zero high-risk under-escalation.
- Category observations are presentation evidence only, not independently verified fraud categories.

## Phase 10 evidence status

- Live Docker Engine/Compose build, migration, health/readiness and application URL are recorded in `reports/evidence/phase10_validation.md`.
- Fictional customer analysis, consented feedback, protected administrator review and session revocation were verified against the running deployment.
- Database row counts persisted across a normal restart; the named PostgreSQL volume was preserved.
- Startup/recovery time, warm HTTP latency, point-in-time resource usage, six protected Phase 9 checksum matches and genuine screenshots are recorded in Phase 10 evidence.
- The corrected Compose paths load the selected Phase 7.2 risk/indicator files and the frozen Phase 7.3 category mapping.
- The selected runtime passed 60/60 controlled development-fixture comparisons and all eight Phase 9 protected checksum checks.
- These are functional prototype measurements, not production load tests or real-world financial-fraud evidence.

## Phase 10.2 evidence status

- Controlled PostgreSQL interruption verified alive health, degraded readiness and safe best-effort analysis; 677 analyses and 2 feedback records remained intact through interruption and successful recovery.
- Required-persistence isolation returned 503 readiness and 503 analysis when PostgreSQL was unavailable.
- Invalid isolated model startup returned no prediction and safe 503 responses; restoring the correct settings restored readiness and analysis.
- Backend container interruption was detected in 3314.82 ms and recovered readiness in 4.79 seconds.
- Live authentication, session lifecycle, login rate limiting, payload robustness and privacy checks passed the stated controlled tests.
- Final database audit found 680 analysis records, 2 feedback records, no active temporary validation account and no prohibited raw-sensitive columns.

## Phase 10.1 evidence status

- A temporary validation administrator completed login, protected-route, logout and post-logout session checks on the final image, then was deactivated.
- The separate `127.0.0.1:55432` test PostgreSQL endpoint was unavailable; no live database destructive integration test was performed.
- The 1/5/10-client workload used 60 development fixtures, 20 requests per client and 3 repetitions where permitted.
- All 560 measured requests succeeded with no HTTP errors or timeouts. Warm-up added 20 requests.
- P95 was 36.42/65.73/143.14 ms and throughput 55.15/105.15/98.49 RPS at 1/5/10 clients.
- The 10-client run triggered the predeclared 90% backend CPU stop condition at 122.81%; 25/50-client levels were not attempted.
- CSV, JSON, PNG/PDF, methodology and analysis evidence is under `reports/phase10_1/`. Browser-observed latency was not measured in the concurrent matrix.

## Phase 11 evidence status

- Fresh Python and Node installations passed; Docker backend/frontend builds passed.
- A separate loopback PostgreSQL test container resolved the previous test-database blocker. Migration lifecycle and 23 isolated PostgreSQL/admin/retention tests passed with a non-superuser app role.
- Fresh-environment backend suite: 52 passed. Frontend suite: 15 passed.
- DVC 3.59.0 status identified Phase 4/4.1 implementation drift and `reports/tables` drift; `dvc.lock` was not overwritten.
- MLflow is intact with 177 runs across two experiments.
- Final ten-requirement status remains 4 PASS, 6 PARTIALLY_VERIFIED, 0 FAIL, 0 NOT_VERIFIED.

