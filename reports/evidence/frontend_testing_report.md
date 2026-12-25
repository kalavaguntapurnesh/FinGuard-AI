# Phase 7 Frontend and Integration Test Report

## Automated frontend suite

Command: `npm test` in `frontend/`.

**Result: 12 tests passed.** The suite covers accessible navigation, input length/no truncation, explicit submit behavior, backend result and explanation rendering, inert hostile markup, all four backend risk outcomes and nullable risk index, model-unavailable errors, degraded persistence, consent/capability-gated feedback, feedback rejection without token disclosure, duplicate-submit prevention, malformed response rejection and rejection of non-loopback API origins. API calls are mocked here; this suite is not a substitute for the live integration checks.

## Build, lint and dependency audit

| Command | Result |
|---|---|
| `npm run build` | Passed: TypeScript build and Vite production bundle generated. |
| `npm run lint` | Passed: zero ESLint findings. |
| `npm audit --audit-level=low` | Passed: zero reported vulnerabilities. |

## Existing backend and model/risk tests

| Command | Result |
|---|---|
| `.venv\Scripts\python.exe -m pytest backend\tests -q` | **38 passed**; one upstream Starlette/AnyIO deprecation warning. |
| `.venv\Scripts\python.exe -m pytest tests\unit\test_phase4_predictor.py tests\unit\test_phase4_risk_engine.py tests\unit\test_phase4_url_features.py tests\unit\test_phase4_development_evaluation.py tests\integration\test_phase4_analysis_service.py -q` | **24 passed**; 14 upstream Matplotlib/PyParsing deprecation warnings. |

The scoped Phase 4 tests load the existing locked artifacts. No model training, TF-IDF fitting, threshold tuning or held-out-scenario evaluation was performed.

## Browser checks

Actual local browser integration verified analysis and consented feedback. The first Tab key reached the skip link; Space toggled consent; Enter submitted feedback. Six routes were checked at 375, 768 and 1440 CSS-pixel widths, with no horizontal overflow. See `end_to_end_integration_report.md` and `ui_ux_design_report.md`.

## Environment

The project virtual environment reported Python 3.10.11 and pytest 8.3.4. Node/npm versions were 24.14.0/11.9.0 during the Phase 7 frontend validation. DVC reported “Data and pipelines are up to date.” A full independent WCAG audit, production browser/device matrix, live service-outage injection, acceptance workload and Phase 9 evaluation remain outstanding.
