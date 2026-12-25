# Proposed Unified Data Dictionary

| Field | Type | Description | Allowed values | Missing handling | Validation | Privacy |
|---|---|---|---|---|---|---|
| record_id | UUID/string | Stable internal record identifier | Generated UUID | Required | Unique | Pseudonymous identifier |
| message_text | text | SMS content | UTF-8 text | Required for content datasets | Length and encoding limits | Sensitive; raw text stored only when authorised |
| original_label | string/enum | Source-defined label | Source-specific documented values | Unknown allowed | Must map to provenance | No inferred label |
| spam_label | enum | SMS spam task label | ham, spam, unknown | Unknown allowed | Mutually exclusive primary label | Task-specific |
| financial_fraud_label | enum | Financial-fraud task label | fraud, not_fraud, unknown | Unknown allowed | Separate from spam label | Avoid unsupported inference |
| primary_threat_category | enum | Main curated fraud category | Legitimate bank, impersonation, payment, credentials, transaction alert, other phishing, unknown | Unknown allowed | Mutually exclusive | Curated only |
| secondary_threat_indicators | array[enum] | Optional supporting indicators | Urgency, pressure, impersonation, credential, PIN/OTP, payment, suspension, verification, unknown | Empty allowed | Controlled vocabulary | No user-derived secret |
| source_name | string | Dataset or collection name | Approved source name | Required | Match manifest | Provenance |
| source_url | URI | Source location | Valid absolute URI | Required for public sources | URI validation | No credential-bearing URL |
| collection_date | ISO date | Date collected or received | YYYY-MM-DD or unknown | Unknown allowed | Valid date | Source metadata |
| message_date | ISO date/time | Message timestamp if available | ISO 8601 or unknown | Unknown allowed | Valid timestamp | Potentially sensitive |
| data_origin | enum | Provenance category | public, licensed, curated, synthetic, unknown | Required | Controlled vocabulary | Redistribution flags |
| label_evidence | text/URI | Evidence supporting the label | Documented source or reviewer rationale | Unknown allowed | Required for curated labels | No fabricated evidence |
| reviewer_status | enum | Review state | unreviewed, reviewed, disputed, rejected | Required | Controlled workflow | Internal access |
| duplicate_group_id | UUID/string | Exact or near-duplicate group | Generated ID | Empty before analysis | Stable within dataset | No raw content |
| campaign_group_id | UUID/string | Campaign-level grouping | Generated ID | Unknown allowed | Stable across sources | No external linkage |
| split_assignment | enum | Dataset partition | train, validation, test, standalone_contemporary, robustness | Required | Group-aware, no leakage | Internal metadata |
| redistribution_status | enum | Permitted release status | allowed, restricted, prohibited, unknown | Required | Source licence review | Licence control |

## Phase 2A source-specific interpretation

- UCI `SMSSpamCollection` is a two-field tab-separated file (`source_label`, `message_text`). Preserve `ham`/`spam` as the source SMS-spam target; do not reinterpret `ham` as a legitimate bank message.
- IMC25 `final_dataset_output.csv` contains source fields for `time`, sender/network metadata, `text`, translation/language, URL shortener, named entity, `scam_type`, and lure principles. Treat `scam_type` as source metadata, not a binary financial-fraud target. Sender/network fields can be identifying or sensitive and require minimisation before any curated use.
- IMC25 `time_day.csv` is headerless weekday/time-of-day data. It does not provide a canonical dated SMS timestamp.
- The unacquired 2024 SMS Phishing Dataset reportedly contains destination numbers; its data-specific rights remain unresolved. Do not add these fields to the unified schema until acquisition is approved.

## Phase 2B processed fields

- `record_id`: deterministic source-line-based UCI identifier or source-derived normalized hash where applicable.
- `redacted_text`: processed text with URL, email and phone placeholders. This is a privacy-preserving representation, not raw SMS content.
- `exact_hash`: SHA-256 of privacy-safe normalized text used only for exact duplicate analysis.
- `duplicate_group_id`: one union-find component identifier for connected exact and near-duplicate relationships.
- `split_assignment`: `train`, `validation` or `test` for eligible UCI records.
- `language_source_metadata`: retained source language label; not independently verified language identification.
- `scam_type`: retained source category; not a verified binary financial-fraud outcome.
- `url_count`, `url_total_length`, `https_url_count`: privacy-safe structural URL indicators.
- `ip_host_indicator`, `punycode_indicator`, `subdomain_count`, `unusual_host_indicator`: non-network structural URL indicators.

## Phase 3 experiment artefacts

- `locked_experiment.json`: validation-selected model/configuration, hyperparameters, score semantics, operating threshold, data version, artifact checksum and explicit frozen-test scope. It contains no message text.
- `phase3_validation_results.csv`: aggregate cross-validation/validation metrics, runtime, serialized model size and configuration identifiers; no per-message predictions.
- `phase3_cv_search_results.csv`: aggregate grouped-fold hyperparameter results; no message content or learned vocabulary.
- `phase3_locked_test_metrics.json` / `.csv`: aggregate frozen-test metrics and group-bootstrap intervals; no record-level predictions.
- `phase3_contemporary_prediction_summary.csv`: aggregate prediction counts and score quantiles only; source labels are not used to claim classification accuracy.
- Global feature-weight summary tables contain weight magnitude, rank and class direction only; token strings and TF-IDF vocabulary are not exported.

## Phase 6 PostgreSQL records

| Table | Stored fields | Purpose and constraints | Explicitly excluded |
|---|---|---|---|
| `model_versions` | UUID, model identifier/algorithm, model and risk-config SHA-256 values, risk version, classification threshold, score type, registration timestamp | Immutable artifact provenance; unique model/risk artifact pair; threshold constrained to [0,1]. | Model files, learned vocabulary, training text |
| `analysis_records` | UUID, opaque request identifier, timestamp, analysis status, risk category/index, spam label/score/score type, model-version FK, risk version, processing duration, controlled financial-indicator IDs, feedback-capability digest and expiry | Derived assessment metadata; risk/score ranges and references constrained; unique request/capability digest. | Raw SMS, redacted SMS, full/host URL, phone, email, credentials, PIN/OTP, stable message hash, plaintext capability |
| `feedback_records` | UUID, analysis FK, timestamp (submission/consent time), controlled feedback category, optional perceived-risk enum, explicit `consent_given=true`, pending/reviewed/rejected state, review timestamp, reviewer FK and review outcome | One structured feedback record per analysis; consent is required and recorded; submission remains unverified until reviewed. | Free text, message content, automatic training label |
| `admin_users` | UUID, username, password hash, role, active flag, created/updated timestamps | Prepared schema for future administrator authentication and review assignment. No seed account or public administrator route exists in Phase 6. | Plaintext password, default administrator credentials |
| `audit_events` | UUID, event type, optional actor UUID, target type/UUID, timestamp, outcome, bounded JSON metadata | Append-only at the ORM layer; records structured feedback submission without message/token data. Retention cleanup may delete expired events. | Message, URL, capability, credential or free-form notes |

The configured default retention is 30 days for analysis and feedback, with the same cutoff for audit records. `scripts/retention_cleanup.py` is dry-run by default; deletion requires both `--apply` and `ALLOW_RETENTION_DELETION=true`. `database/monitoring.sql` contains aggregate-only operational queries. The verified PostgreSQL migration head is `20261225_0002`; no `create_all` operation is used by application startup.

