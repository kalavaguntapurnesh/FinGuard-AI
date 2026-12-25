# API Integration Report

## Running application

The TestClient integration suite started the actual local model and API lifespan. It verified root, liveness, readiness, Swagger UI, ReDoc and actual `/openapi.json`. A checksum-mismatch startup test and a simulated startup-loader failure verified not-ready/readiness output and controlled unavailable responses.

The API response was compared to direct `AnalysisService` output for the same fictional message. Prediction, spam score, financial risk, financial indicator evidence, URL analysis and recommendations matched; request identifiers and timing are request-specific and excluded from parity checks.

## Functional demonstrations

`backend/examples/api_demonstration_cases.json` defines the eight fictional cases. `scripts/run_api_demonstrations.py` sent each through the local FastAPI application and saved only responses to `reports/phase5/api_demonstrations.json`.

| Case | HTTP status | Returned risk category |
|---|---:|---|
| Potential account suspension phishing | 200 | High risk |
| Credential request | 200 | Medium risk |
| Suspicious payment request | 200 | Medium risk |
| Transaction notification | 200 | Low observed risk |
| OTP warning | 200 | Low observed risk |
| Ordinary personal message | 200 | Low observed risk |
| Ambiguous short message | 200 | Low observed risk |
| Malformed URL | 200 | Insufficient evidence |

These are output demonstrations, not claims about real-world fraud labels or validation accuracy.

## Error and schema checks

Tests cover empty and whitespace input, invalid message types, maximum length, extra fields, malformed JSON, unsupported content type, oversized body, unavailable service, checksum mismatch, soft-budget overrun and unexpected analysis error. Invalid inputs receive sanitized error bodies; internal exception details and raw request content are not returned.

The API contract is documented in `docs/api_contracts.md`. The generated OpenAPI document is `reports/phase5/openapi.json`.
