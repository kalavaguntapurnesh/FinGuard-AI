# Architecture

## Architectural style

FinGuard AI uses a modular monolith: a React frontend communicates with a Python FastAPI application, while domain services separate classification, fraud indicators, URL analysis, hybrid assessment and explainability. PostgreSQL is the optional persistence layer. Microservices are not planned.

## Mermaid diagrams

### 1. System context

```mermaid
flowchart LR
    Customer -->|Suspicious SMS| FinGuard[FinGuard AI]
    Admin -->|Review and monitor| FinGuard
    FinGuard -->|Risk and explanation| Customer
    FinGuard -->|Feedback review and metrics| Admin
```

### 2. Component architecture

```mermaid
flowchart TB
    UI[React frontend]
    API[FastAPI API]
    Validation[Validation schemas]
    Text[Preprocessing and TF-IDF]
    ML[Spam classifier]
    Fraud[Financial fraud indicators]
    URL[Static URL analysis]
    Hybrid[Hybrid risk engine]
    Explain[XAI evidence assembly]
    DB[(PostgreSQL)]
    Monitor[Monitoring]

    UI --> API --> Validation
    Validation --> Text --> ML
    Validation --> Fraud
    Validation --> URL
    ML --> Hybrid
    Fraud --> Hybrid
    URL --> Hybrid
    Hybrid --> Explain --> API --> UI
    API --> DB
    API --> Monitor
```

### 3. Dataset engineering pipeline

```mermaid
flowchart LR
    Sources[Verified sources] --> Ingest[Ingestion and provenance]
    Ingest --> Clean[Clean and normalise]
    Clean --> Dedupe[Duplicate and campaign grouping]
    Dedupe --> Validate[Overlap and label validation]
    Validate --> Split[Group-aware splits]
    Split --> Frozen[Frozen datasets]
```

### 4. Model training pipeline

```mermaid
flowchart LR
    Train[Training split] --> Preprocess[Training-fitted preprocessing]
    Preprocess --> Models[NB / SVM / Logistic Regression]
    Models --> Compare[Validation comparison]
    Compare --> Select[Documented selection]
    Select --> Freeze[Versioned model artifact]
    Compare --> MLF[MLflow evidence]
    Split[Group-aware test split] --> Evaluation[Frozen evaluation]
    Freeze --> Evaluation
```

### 5. Inference pipeline

```mermaid
flowchart LR
    Input[Untrusted SMS] --> Validate[Validate]
    Validate --> Preprocess[Preprocess]
    Preprocess --> Spam[Spam classification]
    Validate --> Indicators[Fraud indicators]
    Validate --> URLs[Static URL extraction]
    Spam --> Hybrid[Hybrid assessment]
    Indicators --> Hybrid
    URLs --> Hybrid
    Hybrid --> Explain[Evidence-linked explanation]
    Explain --> Response[Risk and recommendations]
```

### 6. Hybrid risk assessment

```mermaid
flowchart TD
    Evidence[Available evidence] --> Insuff{Sufficient evidence?}
    Insuff -->|No| Unknown[Insufficient evidence]
    Insuff -->|Yes| Scores[Documented component scores]
    Scores --> Threshold[Validated thresholds]
    Threshold --> Low[Low observed risk]
    Threshold --> Medium[Medium risk]
    Threshold --> High[High risk]
```

### 7. Customer interaction sequence

```mermaid
sequenceDiagram
    participant C as Customer
    participant F as Frontend
    participant A as API
    participant E as Risk Engine
    C->>F: Submit suspicious SMS
    F->>A: Validated analysis request
    A->>E: Classification and indicator evidence
    E-->>A: Risk, explanation and recommendations
    A-->>F: Assessment response
    F-->>C: Display protective decision support
```

### 8. Database entity relationships

```mermaid
erDiagram
    MODEL_VERSIONS ||--o{ ANALYSIS_RECORDS : versions
    ANALYSIS_RECORDS ||--o| FEEDBACK_RECORDS : receives
    ADMIN_USERS ||--o{ FEEDBACK_RECORDS : reviews
    ADMIN_USERS ||--o{ AUDIT_EVENTS : acts
```

### 9. Administrator feedback review

```mermaid
sequenceDiagram
    participant A as Administrator
    participant API as API
    participant DB as Database
    A->>API: Authenticate
    API->>DB: Retrieve pending feedback
    A->>API: Submit reviewed status
    API->>DB: Store review and audit fields
```

### 10. Monitoring and failure handling

```mermaid
flowchart LR
    Request[Request] --> API[API]
    API --> Metrics[Latency, errors, availability]
    API --> Outcomes[Risk outcome distributions]
    Metrics --> Alert[Failure detection]
    Outcomes --> Review[Human operational review]
    Alert --> Recovery[Restart / rollback / safe degraded state]
```

## Phase 4 and Phase 5 implementation boundary

Phase 4 implements the local domain analysis service. Phase 5 wraps that service in a local FastAPI application with typed schemas, startup integrity checks, liveness/readiness, analysis/model/risk information routes, privacy-safe request logging, restricted CORS, bounded synchronous analysis concurrency and a soft post-completion analysis budget. The backend loads the locked local Joblib pipeline once, extracts redacted text features, performs offline static URL parsing, matches configuration-driven financial indicators, computes a transparent heuristic risk index and generates deterministic recommendations.

The API returns separate SMS-spam, financial-rule, static-URL, hybrid-risk and model-explanation evidence. Raw SMS text, raw URL links and private character fragments are not returned or stored by the API. Only the exact repository-locked model and risk/indicator configuration paths are accepted; alternate configured paths fail readiness rather than silently changing the verified system.

Phase 6 adds optional PostgreSQL persistence of derived analysis metadata, short-lived capability-authorised structured feedback, model provenance, append-only application audit events, migrations, and a count-first retention utility. It does not store raw SMS, URLs, credentials, PINs, OTPs, free-text feedback or feedback capabilities. Administrator login/review/metrics endpoints, public deployment and automatic retraining remain unimplemented. The database-ready schema is not an implemented administrator access-control system. Synchronous inference cannot be forcibly cancelled by the soft analysis budget; a completed over-budget result is discarded, while its worker runs to completion before releasing its concurrency slot.

Phase 7 adds a responsive React/TypeScript single-page frontend over the existing local API. Its environment-configured API origin is validated as loopback-only; the browser uses health/readiness, analysis, model-info, risk-info and capability-authorised feedback endpoints. Request/response structures are runtime-checked. Raw text and the one-time feedback capability exist only in transient React/request memory; message text is never written to browser storage, analytics or frontend logs. Backend-returned content is rendered as text, suspicious URLs are never links, and the backend risk category remains the only risk-decision source. Optional persistence and consent-based structured feedback use the existing PostgreSQL integration. The interface contains no administrator login, review queue, metrics dashboard or public registration. Administrator capabilities remain deferred to Phase 8. Phase 7 validation uses the local Vite/API/PostgreSQL stack and fictional messages; it does not establish production readiness, verified financial-fraud performance, or a comprehensive accessibility/security certification.

Phase 7.3 adds a separate presentation-only threat-category component after risk/recommendation assembly. It maps existing matched indicator IDs through a versioned category configuration, supports deterministic multi-label observations and a no-observed-category outcome, but does not affect scoring, model output or recommendations. The optional API field is backward-compatible and is displayed as cautious evidence in the React results page.

Phase 8 adds a separate administrator trust boundary. PBKDF2 password verification and revocable opaque bearer sessions protect versioned `/api/v1/admin/*` routes. The dashboard reads persisted derived analysis, feedback and model metadata plus process-local HTTP telemetry. Threat-category identifiers are persisted without raw message or URL content. Feedback review updates a constrained status/outcome and appends an audit event. These controls remain a local academic prototype, not a production authentication or security-certification boundary.

## Architectural alternatives

- Microservices were rejected for Phase 1 scope and operational overhead.
- Live reputation querying was rejected because it violates the static, defensive scope and can create unverified claims.
- Raw SMS retention was rejected by default because of privacy risk.

## Frontend test location

Frontend tests are located in `frontend/src/tests/`, alongside the source tree. This follows the requested project structure and keeps component/page/service tests co-located by frontend package. No separate `frontend/tests/` directory is created, avoiding duplicate test locations; cross-application integration and end-to-end tests remain under the top-level `tests/` tree.

Phase 7 delivers the customer-facing pages and API integration only. The administrator sequence diagrams and administrator data relationships above describe deferred Phase 8 work, not implemented routes or access controls.

