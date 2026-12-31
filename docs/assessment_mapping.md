# Assessment Criteria Mapping

| Assessment criterion | Project component | Planned evidence | Requirement link | Status |
|---|---|---|---|---|
| 1. Artefact Overview and Implementation — 20 | Architecture and runnable modular monolith | README, API, migrations, persistence evidence and Phase 7 frontend reports/screenshots; Docker remains future work | FR-001 to FR-009, SEC-002, SEC-005, DB-001, NFR-004 | Phase 7 customer interface and API integration implemented locally; administrator and deployment scope remains incomplete |
| 2. Data, Methodology and Reproducibility — 20 | Provenance, cleaning, splits and experiments | `data/manifests/dataset_sources.json`, acquisition/feasibility reports, inventory/statistics tables, frozen split manifest and DVC/MLflow evidence | DR-001 to DR-004, ML-001 to ML-004, REP-001 | Historical evidence frozen and MLflow/DVC provenance audited; clean Phase 4/4.1 DVC reproduction remains unresolved |
| 3. Verification, Validation and Experimental Results — 30 | Tests, measured historical experiments and functional integration | Phase 3/9 metrics, 52 backend, 15 frontend and isolated PostgreSQL tests, Phase 10/11 evidence | NFR-001, NFR-002, NFR-004, ML-001 to ML-004, FR-009 | Historical and local integration checks verified; Colab, human-participant and original-fixture evidence remain limited |
| 4. Deployment, Scalability, Monitoring and Responsible AI — 20 | Local PostgreSQL, aggregate queries, privacy, security and responsible interface | Docker deployment, 10.1 scalability, 10.2 recovery/security, monitoring and risk evidence | SEC-001 to SEC-007, ETH-001, OPS-001 to OPS-004, REP-002, NFR-003, NFR-004 | Live loopback deployment, isolated tests and controlled failures verified; production capacity/security certification remains out of scope |
| 5. Critical Reflection and Improvements — 10 | Limitations and future work | Report, risk register, roadmap and Phase 11 outstanding limitations | Risk and RQ evidence | Phase 11 limitations consolidated; final report submission pending |

This matrix is a planning traceability aid. It does not claim that criteria or marks have been achieved.

## Phase 4 evidence status

| Area | Evidence | Status |
|---|---|---|
| Hybrid implementation | Local analysis service, rule catalogue, static URL extractor and recommendation module | Implemented at development boundary |
| Explainability | Actual Logistic Regression TF-IDF coefficient contributions and reconstruction test | Implemented |
| Experimental protocol | 60-development/40-held-out partition lock; only development data used | Implemented; held-out untouched |
| Development evaluation | Risk agreement, ablation, indicator/action coverage and component latency | Reported as synthetic engineering evidence |
| Responsible AI | Spam/financial target separation, uncertainty and privacy-safe output | Explicit limitations documented |

## Phase 5 evidence status

| Area | Evidence | Status |
|---|---|---|
| Backend integration | FastAPI application over existing Phase 4 service; no duplicate classifier/risk implementation | Implemented; local prototype only |
| Security and privacy | Request validation/body limit, request IDs, restricted CORS, safe errors, no outbound URL calls, privacy-safe request logs | Backend tests and security report; frontend/admin controls remain pending |
| API verification | Actual local model startup, readiness, OpenAPI, eight fictional examples and direct-service parity | Verify current results in `reports/evidence/phase5_validation.md` |
| Performance | Local loopback HTTP smoke benchmark with small 1/5/10-client workloads | Preliminary only; not Phase 9 acceptance or production scalability evidence |

## Phase 6 evidence status

| Area | Evidence | Status |
|---|---|---|
| PostgreSQL schema | Alembic upgrade/downgrade/re-upgrade on isolated test database; `alembic check` against development DB | Verified locally |
| Privacy-minimised persistence | Analysis schema inspection, capability digest and structured feedback integration tests | Verified for implemented API/database paths; no formal privacy review |
| Operational safeguards | Degraded/best-effort and required-persistence outage tests; dry-run-first retention command; aggregate SQL monitoring queries | Local prototype verified; production operations not established |
| Benchmark | Persistence enabled/disabled comparison with workload, hardware and measurement boundaries | Local, small-sample comparison only |
| Administrator access | Prepared user/reviewer/audit schema; no login/review/metrics endpoint or seed account | Not implemented |
| Deployment | Local PostgreSQL cluster and loopback-only test; Docker database deployment not configured | Deferred |

## Phase 7 evidence status

| Area | Evidence | Status |
|---|---|---|
| Customer frontend | Responsive React/TypeScript overview, analysis, results, performance, pipeline, privacy and about pages | Implemented locally; no administrator UI |
| API integration | Actual health/readiness, analysis, model-info, risk-info and capability-protected feedback endpoints | Verified against local FastAPI and PostgreSQL; local-only |
| Safety and privacy | Safe text rendering, loopback-only API origin, transient message/capability state, no external URL requests or browser storage | Focused tests and local browser checks passed; independent review remains outstanding |
| Accessibility and responsive UI | Keyboard navigation, labels/statuses, reduced-motion styling and 375/768/1440 viewport overflow checks | Representative checks recorded; contrast audit and full WCAG 2.2 AA review pending |
| Testing | Frontend Vitest/RTL, backend suite and scoped Phase 3/4 ML suite | See `reports/evidence/frontend_testing_report.md`; Phase 9 system/load tests remain outstanding |
| Screenshots | Actual local browser captures under `reports/phase7/screenshots/` | Captured with fictional messages only; no capability tokens or credentials |
| Phase 8 and deployment | Administrator login/review/metrics and Docker | Explicitly deferred; not implemented in Phase 7 |

## Phase 8 evidence status

| Area | Evidence | Status |
|---|---|---|
| Authentication | PBKDF2 password hashes, opaque revocable sessions and failed-login protection | Implemented locally and tested |
| Protected APIs | Overview, risk, category, performance, health and feedback routes | Implemented with bearer authentication |
| Dashboard | React API-backed overview, risk, category, performance, health and feedback views | Implemented; genuine loopback screenshots captured |
| Database | Revision `20261228_0003`, session table, category fields and expanded review states | Migrated in test/development loopback databases |
| Human review | Structured pending/review/dismiss/investigate transitions and audit events | Implemented without online learning |

## Phase 9 evidence status

| Area | Evidence | Status |
|---|---|---|
| Protocol freeze | Timestamped protocol/config/freeze record before held-out access | Verified |
| Historical Track A | Locked UCI test confusion counts and metrics | Reused without retraining |
| Contemporary Track B | English and banking IMC25 prediction distributions | Descriptive only |
| Held-out Track C | Exactly 40 scenarios across five approaches | Completed |
| Held-out refined hybrid | 19/40 agreement; 3/7 high-risk under-escalation | Reported honestly |
| Rules-only comparison | 21/40 agreement | Rules-only exceeded refined hybrid by 2 scenarios |
| System and category evaluation | Live HTTP workflow and category summary | Completed at local prototype boundary |

## Phase 7.3 evidence status

| Area | Evidence | Status |
|---|---|---|
| Category design | Separate versioned indicator-to-category mapping for bank impersonation, account restriction, payment, credential, transaction, phishing, refund and social-engineering evidence | Implemented; no probabilities or fraud confirmation |
| API integration | Optional backward-compatible `financial_threat_categories` field and updated OpenAPI schema | Implemented and backend-tested |
| Frontend integration | Observed-category section with names, explanations, supporting indicators and protective advice | Implemented; 14 frontend tests passed |
| Development verification | 60 original and 20 supplementary scenarios; risk agreement and category distribution retained | 54/60, 20/20 and 0 high-risk under-escalations |
| Integrity | Frozen model/test/risk/catalogue checksums plus category-mapping checksum | Verified |

