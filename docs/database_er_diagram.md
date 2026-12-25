# Phase 6 Database Entity Relationships

```mermaid
erDiagram
    MODEL_VERSIONS ||--o{ ANALYSIS_RECORDS : versions
    ANALYSIS_RECORDS ||--o| FEEDBACK_RECORDS : receives
    ADMIN_USERS ||--o{ FEEDBACK_RECORDS : reviews
    ADMIN_USERS ||--o{ AUDIT_EVENTS : acts

    MODEL_VERSIONS {
        uuid model_version_id PK
        string model_identifier
        string algorithm
        string artifact_sha256
        string risk_configuration_version
        string risk_configuration_sha256
        float classification_threshold
        string score_type
        timestamptz registered_at
    }
    ANALYSIS_RECORDS {
        uuid analysis_id PK
        string request_identifier UK
        timestamptz created_at
        string analysis_status
        string risk_level
        int risk_index
        string spam_prediction
        float spam_score
        string spam_score_type
        uuid model_version_id FK
        string risk_configuration_version
        float processing_duration_ms
        json financial_indicator_ids
        string feedback_capability_digest UK
        timestamptz feedback_capability_expires_at
    }
    FEEDBACK_RECORDS {
        uuid feedback_id PK
        uuid analysis_id FK,UK
        timestamptz created_at
        string feedback_type
        string perceived_risk
        boolean consent_given
        string review_status
        timestamptz reviewed_at
        uuid reviewer_id FK
        string review_outcome
        timestamptz updated_at
    }
    ADMIN_USERS {
        uuid admin_id PK
        string username UK
        string password_hash
        string role
        boolean is_active
        timestamptz created_at
        timestamptz updated_at
    }
    AUDIT_EVENTS {
        uuid event_id PK
        string event_type
        uuid actor_identifier FK
        string target_type
        uuid target_identifier
        timestamptz created_at
        string outcome
        json metadata
    }
```

## Boundaries and limitations

- The analysis table intentionally has no message, URL, phone, credential, OTP, raw token or stable message-hash field.
- Feedback is structured, pending human review, unique per analysis and not ground truth.
- A feedback capability is returned only after the analysis row commits; only its SHA-256 digest and expiry are persisted.
- Audit target identifiers are deliberately not foreign keys so audit records can outlive the target during retention windows. Application event hooks reject ORM updates/deletes; this is application-level append-only behavior, not tamper-proof database enforcement.
- `admin_users` and reviewer foreign keys prepare the schema for later administration but Phase 6 has no public admin authentication/review endpoints.
- See [`monitoring.sql`](../database/monitoring.sql) for aggregate-only operational queries and [`data_dictionary.md`](data_dictionary.md) for field definitions.
