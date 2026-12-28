# Architecture Decision Records

## ADR-001: Modular monolith

Decision: use a modular monolith rather than microservices.

Reason: lower deployment and operational complexity for an MSc prototype. It preserves module boundaries for future scaling.

Trade-off: one backend deployment; later independent scaling would require refactoring.

Status: Implemented as the local prototype architecture.

## ADR-002: Static URL analysis

Decision: do not visit or resolve suspicious URLs.

Reason: avoid unsafe live scanning, network ambiguity and unverified reputation claims.

Trade-off: limited evidence compared with live reputation systems.

Status: Implemented for the analysis pipeline; live URL retrieval remains prohibited.

## ADR-003: PostgreSQL for persistence

Decision: use PostgreSQL for metadata and administrator workflows.

Reason: relational transactions and migration tooling support accountable review and data lifecycle control.

Trade-off: operational setup is more complex than a local store.

Status: Implemented locally for Phase 6; external storage and production deployment are not configured.

## ADR-005: Opaque revocable administrator sessions

Decision: use PBKDF2-SHA256 password hashes and opaque bearer sessions stored only by SHA-256 digest.

Reason: avoid plaintext passwords/tokens while keeping the local prototype independent of additional authentication infrastructure.

Trade-off: bearer tokens remain in transient frontend memory and require server-side expiry/revocation; distributed token infrastructure and production MFA are not included.

Status: Implemented locally in Phase 8.

## ADR-004: Raw SMS not stored by default

Decision: store analysis metadata rather than raw message text unless explicitly justified.

Reason: privacy and data minimisation.

Trade-off: weaker debugging traceability; the prototype retains derived assessment metadata for 30 days by default, with count-first dry-run cleanup and explicit deletion opt-in. No stable message hash is stored.

Status: Implemented for analysis persistence; no raw SMS retention exception is configured.

