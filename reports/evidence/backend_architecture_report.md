# Backend Architecture Report

## Phase 5 boundary

The application uses FastAPI as a thin API layer over the existing Phase 4 `AnalysisService`. The route maps its results into typed Pydantic response models; it does not duplicate classification, URL analysis, indicator matching or hybrid-risk logic. Synchronous endpoints let FastAPI use its worker pool for CPU-bound inference, and a bounded semaphore caps simultaneous analyses.

At startup, the lifespan loader checks the model and risk-policy SHA-256 values, validates supported versions and loads the existing model/service once. Alternate configured artifact/configuration paths are rejected rather than implicitly trusted. If loading fails, `/ready` returns HTTP 503 with component availability and analysis returns a controlled 503.

Configuration comes from Pydantic Settings and safe local defaults in `.env.example`. Middleware assigns request IDs, bounds request bodies, enforces JSON for analysis requests, adds security/cache headers and emits structured request metadata without request bodies. CORS allows only configured explicit origins, with credentials disabled. Swagger UI and ReDoc are enabled in local development.

## Local execution

From the `FinGuard-AI` project directory on Windows:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-backend.txt
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

On a portable Python installation, after activating the environment and installing the same requirements:

```text
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000/docs`; run tests with `python -m pytest -q`. Verify the model/risk artifact checks with `python -m pytest backend/tests/test_api.py::test_runtime_loads_model_and_risk_once -q`. Export the current OpenAPI schema with `python -m scripts.export_api_openapi`.

## Explicit limitations

The analysis timeout is a soft result budget checked after synchronous inference. Over-budget results are discarded, but active CPU work is not forcibly cancelled. The API has no user/admin authentication, database, persistent feedback, rate limiting, frontend or production deployment controls. Do not expose it publicly. CORS is not authentication.
