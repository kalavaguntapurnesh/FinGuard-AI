# API Contracts

Phases 5–6 implement `GET /`, `GET /health`, `GET /ready`, `POST /api/v1/analyse`, `POST /api/v1/feedback`, `GET /api/v1/model/info`, and `GET /api/v1/risk/info`. They are local prototype contracts, not production guarantees. Administrator login, feedback review, and administrator metrics routes remain **proposed and unimplemented**. Request/response examples contain no real credentials or personal data. Errors use a consistent JSON shape:

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Request could not be processed.",
    "request_id": "opaque-correlation-id"
  }
}
```

Implemented error messages do not echo SMS bodies or validation inputs. Request identifiers are opaque correlation values. Application request logs omit body content.

## POST /api/v1/analyse

- **Purpose:** Analyse an SMS and return spam classification, financial indicators, static URL evidence, risk outcome and protective guidance.
- **Request schema:** `{ "message": "string (required, 1–2000 characters)" }`. Unknown fields are rejected.
- **Response schema:** Typed JSON with `request_id`, nullable `analysis_id`, nullable one-time `feedback_capability`, `persistence_status` (`stored|unavailable|disabled`), `analysis_status`, `model_available`, `spam_classification` (prediction, score, score type, threshold and dataset/model identifiers), `financial_risk` (policy, level, nullable heuristic index, rationale, component scores, evidence and abstention), `financial_indicators`, optional `financial_threat_categories` (mapping version, ordered observed category objects and an optional no-observed-category object), `url_analysis` (structural indicators and interpretation), `model_explanation` (method and contribution values without character fragments), `recommendations`, component and total processing durations, uncertainty and version hashes/identifiers. Categories contain stable IDs, names, descriptions, supporting indicator IDs and privacy-safe explanations; they do not contain probabilities or raw message text. The response does not contain raw message text or active URLs.
- **Validation:** JSON object, non-empty string after whitespace check, configured 2,000-character ceiling, malformed JSON handled explicitly, extra fields rejected. URL analysis is static only. Spam and financial-risk outputs remain distinct.
- **Authentication:** None in this local prototype. CORS is a browser-origin policy, not authentication. Rate limiting and abuse controls remain future work.
- **Expected status:** 200, 400 malformed JSON, 413 oversized body, 415 unsupported content type, 422 invalid fields/length, 500 unexpected analysis failure, 503 unavailable model/service, bounded capacity, or required persistence.
- **Error handling:** `{ "error": { "code": "string", "message": "safe public message", "request_id": "opaque id" } }`; analysis does not return a fabricated result on model failure. An insufficient-evidence risk category can be a valid analysis outcome.
- **Privacy:** Only derived analysis metadata is persisted; no raw SMS, URL, credential, PIN, OTP, or stable message hash is stored. A 32-byte random feedback capability is returned only after commit; only its SHA-256 digest and 15-minute expiry are persisted. Application logs omit request bodies, credentials, PINs, OTPs, URLs and capabilities. Private character fragments and active suspicious links are not returned.

## GET /

- **Purpose:** Identify the application and local documentation location.
- **Request schema:** No body or query.
- **Response schema:** `{ "name": "string", "version": "string", "purpose": "string", "api_documentation": "string" }`.
- **Validation:** No user-controlled input.
- **Authentication:** None for local development.
- **Expected status:** 200.
- **Error handling:** Framework-safe generic error response.
- **Privacy:** No secrets or internal filesystem paths.

## GET /api/v1/model/info

- **Purpose:** Return privacy-safe classifier metadata and historical SMS evaluation summary.
- **Request schema:** No body or query.
- **Response schema:** `{ "model_identifier": "string", "algorithm": "string", "feature_extraction": "string", "classification_threshold": "number", "score_type": "string", "historical_evaluation": "aggregate metrics", "intended_use": "string", "known_limitations": ["string"] }`.
- **Validation:** No user-controlled input; service must be ready.
- **Authentication:** None for local prototype.
- **Expected status:** 200, 503 model unavailable.
- **Error handling:** Standard error envelope; no fabricated model metadata.
- **Privacy:** No local paths, coefficients, feature vocabulary, SMS examples or private character fragments.

## GET /api/v1/risk/info

- **Purpose:** Describe the frozen deterministic risk policy and its limitations.
- **Request schema:** No body or query.
- **Response schema:** `{ "risk_engine_version": "string", "supported_risk_levels": ["string"], "evidence_sources": ["string"], "scoring_explanation": "string", "limitations": ["string"] }`.
- **Validation:** No user-controlled input; service must be ready.
- **Authentication:** None for local prototype.
- **Expected status:** 200, 503 risk engine unavailable.
- **Error handling:** Standard error envelope; no success-shaped fallback.
- **Privacy:** No paths, secrets or raw message content. Heuristic scores are not fraud probabilities.

## POST /api/v1/feedback

- **Purpose:** Submit optional structured feedback for human review against one persisted analysis.
- **Request schema:** `{ "analysis_id": "UUID", "capability_token": "short-lived opaque string", "feedback_type": "suspected_scam|believed_legitimate|unsure|incorrect_risk_assessment|explanation_unclear|recommendation_not_helpful", "perceived_risk": "LOW_OBSERVED_RISK|MEDIUM_RISK|HIGH_RISK|INSUFFICIENT_EVIDENCE|null", "consent": true }`. Unknown fields, including free text, are rejected.
- **Response schema:** `{ "feedback_id": "UUID", "status": "received_for_review" }`.
- **Validation:** UUID analysis reference, capability length and digest verification, unexpired capability, enumerated fields, explicit consent, one feedback record per analysis.
- **Authentication:** No account login; possession of the 256-bit per-analysis capability is required. This is a prototype capability mechanism, not an administrator session or production identity system.
- **Expected status:** 202 accepted, 400 malformed JSON, 403 invalid/expired capability, 404 unknown analysis, 409 duplicate feedback, 422 invalid fields or missing consent, 503 persistence unavailable.
- **Error handling:** Structured error without echoing tokens or content. Feedback is pending human review and is not verified ground truth.
- **Privacy:** No free text, comments or message content are accepted. Consent, bounded categories and the pending state are stored. Feedback does not trigger automatic retraining.

## Phase 8 administrator routes

The implemented administrator routes are:

- `POST /api/v1/admin/auth/login`
- `POST /api/v1/admin/auth/logout`
- `GET /api/v1/admin/auth/me`
- `GET /api/v1/admin/overview`
- `GET /api/v1/admin/risk-analytics`
- `GET /api/v1/admin/categories`
- `GET /api/v1/admin/performance`
- `GET /api/v1/admin/system-health`
- `GET /api/v1/admin/feedback`
- `PATCH /api/v1/admin/feedback/{feedback_id}`

All routes except login require `Authorization: Bearer <opaque-session-token>`. Responses contain only aggregate or bounded review fields. They do not return raw SMS text, URLs, password hashes, session-token digests or database connection details.

## POST /api/v1/admin/login

- **Purpose:** Authenticate an administrator.
- **Request schema:** `{ "username": "string", "password": "string" }`
- **Response schema:** `{ "access_token": "short-lived bearer token", "token_type": "Bearer", "expires_in": "integer seconds" }`
- **Validation:** Required fields, bounded lengths and secure credential verification; never log credentials.
- **Authentication:** This endpoint establishes a session; all other `/admin` operations require its valid bearer token.
- **Expected status:** 200, 400 malformed, 401 invalid credentials, 429 rate limited.
- **Error handling:** Same generic authentication error for unknown user and wrong password; no account enumeration.
- **Privacy:** Passwords are never returned or logged; tokens are secret and must be redacted. Production storage/hashing policy to be specified before implementation.

## GET /api/v1/admin/feedback

- **Purpose:** List feedback awaiting review or matching permitted filters.
- **Request schema:** Query `status=pending|reviewed|rejected` (optional), `limit` (1–100, default 25), `cursor` (opaque, optional).
- **Response schema:** `{ "items": [{ "feedback_id": "string", "analysis_id": "string", "feedback_type": "enum", "perceived_risk": "enum|null", "submitted_at": "ISO-8601", "status": "enum" }], "next_cursor": "string|null" }`
- **Validation:** Enumerated status, bounded page size and opaque cursor validation.
- **Authentication:** Administrator bearer token; authorised review role required.
- **Expected status:** 200, 400 invalid query, 401 unauthenticated, 403 forbidden, 429 rate limited, 503 storage unavailable.
- **Error handling:** Structured error; do not expose stack traces or unrelated records.
- **Privacy:** Return only structured fields required for review; no free-text comment is stored by the Phase 6 schema.

## PATCH /api/v1/admin/feedback/{id}

- **Purpose:** Record an administrator's review decision.
- **Request schema:** `{ "status": "reviewed|rejected", "review_outcome": "accepted|rejected|inconclusive|null" }`
- **Response schema:** `{ "feedback_id": "string", "status": "reviewed|rejected", "reviewed_at": "ISO-8601", "reviewer_id": "opaque identifier" }`
- **Validation:** Valid identifier and permitted state transition; reject arbitrary fields.
- **Authentication:** Administrator bearer token with review permission.
- **Expected status:** 200, 400 invalid transition/body, 401 unauthenticated, 403 forbidden, 404 unknown feedback, 409 concurrent/state conflict, 422 validation.
- **Error handling:** Structured error; update transactionally and preserve audit evidence.
- **Privacy:** Record minimal reviewer identity and structured decision only. Review does not retrain models.

## GET /api/v1/admin/metrics

- **Purpose:** Retrieve operational aggregates for system monitoring.
- **Request schema:** Query `window=1h|24h|7d` (optional, default 24h).
- **Response schema:** `{ "window": "enum", "request_count": "integer", "error_rate": "number", "latency_ms": { "median": "number", "p95": "number", "p99": "number" }, "model_availability": "number|unknown", "risk_outcomes": { "low": "integer", "medium": "integer", "high": "integer", "insufficient_evidence": "integer" }, "generated_at": "ISO-8601" }`
- **Validation:** Supported window only; aggregate and suppress small groups if needed to reduce re-identification.
- **Authentication:** Administrator bearer token with monitoring permission.
- **Expected status:** 200, 400 invalid query, 401 unauthenticated, 403 forbidden, 503 metrics unavailable.
- **Error handling:** Structured error; distinguish unavailable metrics from zero counts.
- **Privacy:** Operational metrics only. Do not infer model accuracy from unlabelled traffic or return raw message text.

## GET /health (implemented)

- **Purpose:** Liveness check indicating the process is running.
- **Request schema:** No body or query parameters.
- **Response schema:** `{ "status": "alive" }`
- **Validation:** No user-controlled data.
- **Authentication:** None; deployment network policy may restrict exposure.
- **Expected status:** 200 when process responds.
- **Error handling:** If the process cannot respond, the connection fails; do not report health on behalf of an unavailable process.
- **Privacy:** No identifying data or internal configuration returned.

## GET /ready (implemented)

- **Purpose:** Readiness check for dependencies required to serve analysis.
- **Request schema:** No body or query parameters.
- **Response schema:** `{ "status": "ready|degraded|not_ready", "components": { "model": "available|unavailable", "risk_engine": "available|unavailable", "database": "available|unavailable|disabled", "persistence": "available|unavailable|disabled" } }`.
- **Validation:** Dependency checks are bounded and non-mutating.
- **Authentication:** None; deployment network policy may restrict exposure.
- **Expected status:** 200 ready; 200 degraded when persistence is best-effort and unavailable; 503 not ready when model/risk components fail or required persistence is unavailable.
- **Error handling:** Return typed component state; do not expose secrets, stack traces or detailed filesystem diagnostics.
- **Privacy:** No credentials, connection strings or detailed infrastructure data returned.

## Phase 7 browser integration (implemented locally)

The React frontend consumes only the implemented routes documented above:

| Use | Endpoint | Frontend behaviour |
|---|---|---|
| Liveness and dependency state | `GET /health`, `GET /ready` | Shows connection/readiness and distinguishes best-effort persistence degradation from unavailable model/risk components. |
| Analysis | `POST /api/v1/analyse` | Sends `{ "message": "..." }` only after explicit user submission; maximum length follows the backend schema's 2,000-character ceiling. |
| Runtime metadata | `GET /api/v1/model/info`, `GET /api/v1/risk/info` | Displays returned model/risk metadata and known limitations; it does not infer missing values. |
| Optional feedback | `POST /api/v1/feedback` | Shown only for a successfully persisted analysis with its transient capability; requires explicit consent and sends only the supported enums. |

The frontend validates response shapes before rendering them and reports malformed/unexpected responses as service errors. `VITE_API_BASE_URL` defaults to `http://127.0.0.1:8000`; the browser client accepts only HTTP(S) loopback origins (`localhost`, `127.0.0.1` or `::1`) and refuses to send SMS text to any other origin. The local Vite origin is `http://127.0.0.1:5173`, already present in the backend's explicit local CORS allowlist. These controls are not authentication, rate limiting, or production access controls. All `/api/v1/admin/*` contracts above remain proposed; Phase 7 implements no administrator route or UI.

