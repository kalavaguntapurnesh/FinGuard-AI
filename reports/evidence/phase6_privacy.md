# Phase 6 Persistence Privacy Evidence

## Persisted fields

PostgreSQL stores derived analysis categories/scores, version provenance, processing duration, controlled financial-indicator IDs, a random request correlation ID, structured feedback, explicit consent state, and bounded audit metadata. Schema inspection found no analysis columns for raw/redacted message text, URLs, phone numbers, credentials, PINs, OTPs, or stable message hashes. Feedback has no free-text field.

The analysis response issues a 32-byte random feedback capability only after the metadata transaction commits. The database stores only its SHA-256 digest and 15-minute expiry. The capability is excluded from Pydantic model representations and request logs; feedback requires consent and persists only controlled categories with `consent_given=true`. Feedback is pending human review and is not a ground-truth label.

## Checks performed

- PostgreSQL integration tests inspected schema fields and verified the stored digest equals the one-way hash of the in-memory capability; the plaintext token and fictional message/URL/OTP were absent from the record representation and captured logs.
- The database demonstration runner saved two fictional response-only examples and two structured feedback receipts. It strips the capability and verifies that exact submitted messages and the reserved example URL are absent from the JSON evidence.
- Analysis tests block DNS/socket/URL-opening calls while static URL inputs are processed.
- Actual `.env` and the database volume are ignored by Git; `.env.example` is trackable and contains only a replacement placeholder.
- A repository scan found no credential-shaped non-placeholder connection strings or common secret-token patterns outside ignored local files. Test-only unavailable-DB URLs use the literal dummy credentials `unavailable:unavailable`; the setup script constructs URLs from a generated secret without writing the value to source.

## Remaining privacy limits

No formal institutional, legal, or independent privacy review has been completed. The administrator schema and any future administrator view require access-control and safe-rendering review before exposure. Local database encryption, backup handling, secret rotation and production data governance remain unresolved. ORM audit guards do not provide tamper-proof or database-enforced immutability.
