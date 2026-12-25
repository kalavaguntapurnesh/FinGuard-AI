# Phase 5 Validation Evidence

## Scope

The local FastAPI backend wraps the existing Phase 4 analysis service. This phase did not implement database persistence, user accounts, feedback/admin routes, frontend pages, Docker deployment, or Phase 6 work. No model training, TF-IDF fitting, threshold tuning, or held-out-scenario inspection occurred.

## Verified results

- Backend tests: **27 passed**, 1 third-party `BlockingPortal` deprecation warning.
- Complete project test suite: **78 passed**, with 31 third-party deprecation warnings.
- Pinned dependency check: `pip check` reported **No broken requirements found**.
- DVC: `dvc status` reported **Data and pipelines are up to date**.
- Model SHA-256: `c4ecdb4a09a260c74819baea567d145118a639e3756c3b0de151c1f7c46fce6d` (unchanged).
- Risk configuration SHA-256: `c1ce7bad69113ff982c4d095d97e4af9ccb72f4a276f53324fcd419479ba2a20` (unchanged).
- Frozen historical test SHA-256: `10dd4462990e51d128311c06dc77f8c1ebf22105038e0b266c1f5614c7913c84` (unchanged).
- Actual local application tests passed for `/`, `/health`, `/ready`, analysis, model info, risk info, Swagger UI, ReDoc and `/openapi.json`.
- All 8 fictional demonstration requests returned HTTP 200. The output file contains response objects only and does not store request text.
- API/direct-service integration checks matched prediction, spam score, financial risk, financial indicators, static URL result and recommendations for a fictional input.
- The local real-HTTP benchmark completed 320 analysis requests across 1, 5 and 10 sequential clients with 0 HTTP errors.

## Verification boundary

The requests use fictional fixtures and demonstrate software behavior only; they are not independent fraud evaluation or ground truth. Local timing is not a production-capacity claim. The 40 held-out synthetic cases were not accessed. Formal academic approval, privacy review and compatible financial-fraud ground truth remain unresolved.

Detailed endpoint, security and measurement evidence is in `api_integration_report.md`, `api_security_report.md` and `phase5_performance_report.md`. Machine-readable outputs and the generated OpenAPI export are under `reports/phase5/`.
