# Phase 8 Validation Evidence

## Scope

Phase 8 implements authenticated administrator monitoring and feedback review. It does not retrain or tune the historical SMS model, change risk or indicator configuration, inspect held-out scenarios or implement online learning.

## Automated verification

- Targeted Phase 8 security suite: **13 passed**.
- Complete Python/PostgreSQL suite after targeted additions: **112 passed**, 31 warnings.
- Frontend: **15 passed**.
- Frontend lint: passed.
- Frontend production build: passed.
- Migration lifecycle: upgrade, downgrade and re-upgrade passed on the isolated PostgreSQL test database.
- Development PostgreSQL database was migrated to revision `20261228_0003` only on the loopback local cluster.
- `pip check`: no broken requirements.
- `git diff --check`: passed.
- DVC status reported only existing source/output changes requiring no pipeline reproduction; no `dvc repro` or model-training stage was run.

## Protected artifacts

| Artifact | SHA-256 |
|---|---|
| Historical model | `c4ecdb4a09a260c74819baea567d145118a639e3756c3b0de151c1f7c46fce6d` |
| Frozen UCI test | `10dd4462990e51d128311c06dc77f8c1ebf22105038e0b266c1f5614c7913c84` |
| Phase 7.2 risk configuration | `cb88aa809f0d889ecafd9a37e47cc00e4b1aa3adba7769b068872f26af2a818b` |
| Phase 7.2 indicator catalogue | `7ef5f08b94051db448052599ced856b8bb945d51f40d305be03c0069f512b094` |
| Phase 7.3 category mapping | `4a23c0d02828945113c41c6b6e2bc10e42bf03985da96cee7d0c1becf0beaa14` |

## Live demonstration

The loopback FastAPI, PostgreSQL and React services were started. A temporary local administrator was provisioned without default credentials. A fictional suspicious account notice was analysed, persisted and reflected in the administrator dashboard. Structured feedback was submitted and reviewed.

Observed live 24-hour sample:

- Persisted analyses: 4
- Medium-risk assessments: 3
- Low-observed-risk assessments: 1
- High-risk assessments: 0
- Spam predictions: 3
- Ham predictions: 1
- Bank impersonation category count: 2
- Financial phishing category count: 2
- Pending feedback after review: 0
- Average persisted processing duration: 5.4 ms
- P95 persisted processing duration: 9.2 ms
- HTTP error rate: 0.0%

These are fictional/local demonstration records, not real customer activity or fraud ground truth.

## Regression

- Phase 7.2 original exact agreement: 21/60
- Phase 7.2 refined exact agreement: 54/60
- Phase 7.2 high-risk under-escalation: 0/49
- Phase 7.2 supplementary agreement: 20/20
- Phase 7.3 exact agreement: 54/60
- Supplementary agreement: 20/20
- Supplementary low-risk false escalation: 0/16

## Targeted final verification

### Authentication and session enforcement

- **VERIFIED:** missing authentication rejected on every protected admin route with HTTP 401.
- **VERIFIED:** invalid bearer tokens rejected.
- **VERIFIED:** logout revokes the session and the same token is rejected afterward.
- **VERIFIED:** an expired `AdminSession` row is rejected on `GET /api/v1/admin/auth/me`.
- **VERIFIED:** five invalid login attempts return 401; the sixth attempt is 429.

### Metrics and warnings

- **VERIFIED:** known values `[10,20,30,40,100]` produce P95 88.0 ms under the same NumPy linear percentile used by the implementation.
- **VERIFIED:** known 19-success/1-failure telemetry produces 5% error rate.
- **VERIFIED:** known 18-success/2-failure telemetry produces 10% error rate.
- **VERIFIED:** performance warnings are generated for P95 above 1000 ms and HTTP error rate above 5% when the 20-sample minimum is met.
- **VERIFIED:** the system-health component reports database and model unavailable states under controlled runtime flags.

### Privacy and review persistence

- **VERIFIED:** private SMS markers and request bodies are absent from routine log-capture tests.
- **VERIFIED:** administrator database password hashes use `pbkdf2_sha256$` and do not contain the test password.
- **VERIFIED:** analysis schema contains no raw message, raw URL or capability plaintext column.
- **VERIFIED:** feedback review state, outcome, reviewer and reviewed timestamp persist; an append-only audit event records the same review metadata.
- **VERIFIED:** admin response schemas contain no password hash, token digest, raw SMS or raw URL fields.

### Original Part 1 continuity

All ten identifiers remain unchanged in the project evidence:

- FR-01, FR-02, FR-03
- MR-01, MR-02
- NFR-01, NFR-02, NFR-03, NFR-04, NFR-05

The acceptance matrix remains in `reports/evidence/phase7_2_configuration_selection.md` and the original IDs remain distinct from Phase 8 FR-015 and later extensions.

## Acceptance status matrix

| Acceptance criterion | Status |
|---|---|
| Administrator authentication functional | VERIFIED |
| All administrative endpoints protected | VERIFIED |
| Dashboard uses actual/persisted system records | VERIFIED |
| Risk statistics aggregated correctly | VERIFIED |
| Threat categories represented from persisted identifiers | VERIFIED |
| P95 and error-rate monitoring accurately calculated | VERIFIED |
| Monitoring warning thresholds operate with known samples | VERIFIED |
| System health reflects database/model states | VERIFIED |
| Customer feedback can be reviewed | VERIFIED |
| Review status/audit metadata persist | VERIFIED |
| Customer workflow remains functional | VERIFIED |
| Raw SMS/URL/secrets absent from protected privacy surfaces | VERIFIED |
| Migration lifecycle validated | VERIFIED |
| Relevant Phase 8 and Python regressions pass | VERIFIED |
| Protected artifact checksums unchanged | VERIFIED |
| Documentation and evidence updated | VERIFIED |
| All 40 held-out scenarios untouched | VERIFIED |
| Part 1 identifiers and criteria unchanged | VERIFIED |
| Production security certification | NOT TESTED |
| Real-world fraud-ground-truth validation | NOT TESTED |

## Reconfirmation of development regressions

Actual rerun:

- Refined development agreement: 54/60.
- Supplementary agreement: 20/20.
- High-risk under-escalation: 0/49.
- Supplementary low-risk false escalation: 0/16.

The held-out synthetic partition was not read or evaluated.

## Limitations

The 40 held-out synthetic scenarios were not inspected or evaluated. Customer feedback is not verified ground truth and was not used for training or tuning. HTTP telemetry is process-local and resets on restart. Dashboard data is persisted local prototype data, not production-scale traffic.
