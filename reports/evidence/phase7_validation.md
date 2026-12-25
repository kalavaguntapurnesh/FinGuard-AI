# Phase 7 Validation Evidence

## Scope

Phase 7 delivers the local customer-facing React/TypeScript application and integrates it with the existing FastAPI, locked model/risk configuration and PostgreSQL prototype. This is functional local evidence only. Administrator login/review/metrics, Docker deployment, Phase 8 and Phase 9 work are not included.

## Checks performed

| Check | Actual result |
|---|---|
| Required frontend, API-contract and Phase 7 evidence files | Present, including the app entry point, routes, API client, tests, API contract and reports listed below. |
| Frontend tests | `npm test`: **12 passed**. |
| Frontend production build | `npm run build`: **passed**, TypeScript project build and Vite production bundle completed. |
| Frontend lint | `npm run lint`: **passed**, zero ESLint findings. |
| Dependency audit | `npm audit --audit-level=low`: **0 vulnerabilities**. |
| Backend suite | Project `.venv` Python 3.10.11 / pytest 8.3.4: `python -m pytest backend\tests -q`: **38 passed**, one upstream Starlette deprecation warning. |
| Scoped Phase 4 tests | `python -m pytest tests\unit\test_phase4_predictor.py tests\unit\test_phase4_risk_engine.py tests\unit\test_phase4_url_features.py tests\unit\test_phase4_development_evaluation.py tests\integration\test_phase4_analysis_service.py -q`: **24 passed**, 14 upstream Matplotlib/PyParsing deprecation warnings. Tests loaded locked artifacts; no training or threshold selection occurred. |
| DVC | `.venv\Scripts\dvc.exe status`: **Data and pipelines are up to date**. No external remote was configured or used. |
| Live local API readiness | `GET /ready`: HTTP **200**, status `ready`; model, risk engine, database and persistence all reported available. |
| Browser/API/database path | Actual local browser analysis returned a persisted result; consented structured feedback returned the success confirmation. Details are in `end_to_end_integration_report.md`. |
| Responsive rendering | Six application routes checked at 375, 768 and 1440 CSS px. For all 18 route/width combinations, document scroll width equalled client width (360, 753 and 1425 px respectively with the browser's 15 px vertical scrollbar); no horizontal overflow was observed. |
| Keyboard interaction | First Tab focused “Skip to content”; consent could be toggled with Space and feedback submitted with Enter. |
| Git ignore | `.env`, frontend `node_modules`, build output, raw dataset payload and model artifacts are ignored. `.env.example`, raw `.gitkeep`, dataset manifests, DVC metadata and Phase 7 screenshots are not ignored. No force-add was used. |
| Local secrets | A root `.env` exists and is ignored by Git; it was not read, copied or included in evidence. No `frontend\.env` exists. The trackable frontend example contains only the loopback API URL and warns against putting secrets in `VITE_*` values. |
| Artifact integrity | Model, risk configuration and frozen historical test files were not changed by Phase 7; recorded locked SHA-256 values remain `c4ecdb4a09a260c74819baea567d145118a639e3756c3b0de151c1f7c46fce6d`, `c1ce7bad69113ff982c4d095d97e4af9ccb72f4a276f53324fcd419479ba2a20`, and `10dd4462990e51d128311c06dc77f8c1ebf22105038e0b266c1f5614c7913c84`, respectively. |

## Evidence files

- `frontend_architecture_report.md`
- `ui_ux_design_report.md`
- `end_to_end_integration_report.md`
- `frontend_testing_report.md`
- Screenshots in `reports/phase7/screenshots/`: `home.png`, `analysis-results.png`, `insufficient-evidence.png`, `feedback-form.png`, `feedback-confirmation.png`, `performance.png`, `how-it-works.png`, `privacy.png`, `about.png`, and `mobile-home.png`.

## Limitations and outstanding work

- Frontend 503/degraded-state handling is covered by focused component tests; no live service-stop fault injection was performed during this validation.
- The responsive and keyboard checks are representative, not a complete WCAG 2.2 AA, contrast, screen-reader or browser/device matrix audit. No axe audit was run.
- The functional examples are fictional and do not establish fraud ground truth, model accuracy, a service-level objective, capacity or production readiness. No acceptance/load workload was run.
- Successful demo analysis metadata and structured feedback remain in the local development database; no raw SMS or capability tokens are stored there. The database was not recreated or deleted during this work.
- Formal academic approval remains unconfirmed; exact original Part 1 requirements still need extraction from the submitted report. Privacy/security and banking ground-truth limitations remain open.
- Phase 8 administrator work and Phase 9 comparative/system evaluation have not started. No model training, TF-IDF fitting, threshold tuning, dataset download, DVC reproduction, or held-out-scenario inspection/evaluation occurred.

Phase 7 is complete at the local prototype boundary. The project remains uncommitted; pre-existing staged DVC metadata was preserved.
