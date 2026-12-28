# Ethics and Privacy

## Data minimisation

Raw SMS messages should not be stored by default. Derived analysis metadata, model versions and structured feedback may be persisted for the documented 30-day default retention period. No raw SMS, URLs, phone numbers, credentials, PINs or OTPs are stored in the Phase 6 database. Feedback has no free-text field and remains pending human review; it is not ground truth or a training label.

## Untrusted content

SMS text and extracted URLs are untrusted input. Processing must validate length and encoding, avoid execution, and prevent unsafe rendering or injection.

## Static URL safety

URL analysis uses only extraction and static characteristics. It must not visit, execute, resolve or open suspicious URLs. “HTTPS” is not interpreted as proof of safety.

Persisted analyses contain only a request correlation identifier, output categories/scores, version provenance, processing duration, controlled indicator IDs and (when feedback consent is used) a one-way digest and expiry for a short-lived capability. The plaintext capability is returned once and must not be written to logs or evidence. PostgreSQL is configured for local loopback use; the generated `.env` and database volume are ignored by Git. Application role permissions are restricted, but production credential rotation, encrypted backups and formal privacy/security review are not yet evidenced.

Retention is dry-run by default. Deletion requires both `--apply` and `ALLOW_RETENTION_DELETION=true`; cleanup removes expired analyses, dependent feedback and corresponding/expired audit events transactionally. The local operator must inspect count output before enabling deletion. Schema-level immutability is not claimed: audit events have application ORM guards, which do not prevent privileged SQL changes.

## Human oversight

Feedback must be reviewed by an administrator. Feedback must not trigger automatic retraining. False-positive and false-reassurance risks require explicit protective language and review.

## Participant evaluation

Human participants require institutional ethics approval and informed consent. Collected feedback should be minimised and participant withdrawal honoured. If approval or access is unavailable, scenario-based validation is used and its limitations disclosed.

## Phase 8 administrator oversight

Phase 8 persists only derived category identifiers and review metadata. It does not persist raw message or URL content in the administrator dashboard. Administrator passwords are hashed and bearer sessions are stored only by digest. Dashboard counts are aggregated and must not be presented as real fraud incidents or production-scale evidence. Feedback review is structured human oversight; it does not become verified ground truth or trigger retraining.

## Responsible claims

Results must distinguish spam classification from financial-fraud risk. Low observed risk must not be presented as confirmation that a message is safe. All evidence and probability claims must be traceable to measured outputs.

