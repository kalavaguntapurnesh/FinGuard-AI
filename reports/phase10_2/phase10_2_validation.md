# Phase 10.2 Validation

## Scope

Phase 10.2 tested controlled local failures and recovery of the existing Docker deployment without changing the frozen model, risk policy, indicators, category mapping or Phase 9 results. The main database volume was not deleted.

## Final state

- Application: `http://127.0.0.1:8080`
- Backend, frontend and PostgreSQL: running and healthy
- `/health`: alive
- `/ready`: ready
- Running risk: `phase7_2-refined-risk-v1`
- Running indicator catalogue: `financial-indicators-phase7_2-candidate-v1`
- Running category mapping: `financial-threat-categories-v1`
- Final database: 680 analysis records and 2 feedback records
- Active temporary validation accounts: 0

## Database interruption

PostgreSQL was stopped temporarily. Health remained 200/alive. After the configured database timeout, readiness returned HTTP 200 with status `degraded`, database/persistence `unavailable`, while model/risk remained available. A fictional analysis completed with HTTP 200 and `persistence_status: unavailable`.

PostgreSQL became healthy in 5.82 seconds. `/ready` returned ready in 29.30 ms and a subsequent fictional analysis persisted successfully in 69.66 ms. Existing records were preserved: 677 analyses and 2 feedback before the outage; 678 analyses after one successful recovery analysis. The main database was never reset or removed.

## Required-persistence isolation

An isolated loopback instance was started with an unreachable PostgreSQL URL and `ANALYSIS_PERSISTENCE_POLICY=required`. `/ready` returned 503 with status `not_ready`, and analysis returned 503 `ANALYSIS_PERSISTENCE_UNAVAILABLE`. No data was written.

## Model interruption

An isolated loopback instance was started with an invalid model path. It remained alive at `/health`, `/ready` returned 503 with model/risk unavailable, and analysis returned 503 `ANALYSIS_UNAVAILABLE` with no prediction. The correct-settings instance was restored on the isolated port; `/ready` became ready and analysis returned HTTP 200 with the selected risk policy. The frozen model was not modified, replaced or deleted.

## Service interruption

The backend container was stopped and recreated without recreating PostgreSQL or deleting the volume. The frontend detected unavailability in 3314.82 ms. Recreated backend readiness returned in 4.79 seconds. The next analysis returned the selected risk policy and `persistence_status: stored`.

## Automated and live security

- API suite: 29 passed.
- Missing auth: 401.
- Invalid bearer token: 401.
- Repeated invalid login: 401, 401, 401, 401, 401, 429.
- Valid temporary login: 200.
- Protected `me`, overview, risk, categories, performance, system-health and feedback routes: 200.
- Logout: 200.
- Reused revoked token: 401.
- Expired token: 401.
- Malformed JSON: 400.
- Invalid payload: 422.
- Oversized payload: 413.
- Malformed URL: HTTP 200 with offline static malformed-URL handling; no network request.
- No prohibited raw SMS, raw URL, phone, credential, PIN, OTP or plaintext-capability columns were found.
- No matching fictional-text or validation-account exposure was found in recent backend logs.

## Limitations

This is controlled local failure and recovery evidence, not production failover, disaster recovery or formal security certification. Frontend-container interruption and browser-observed detection were not measured. The separate `127.0.0.1:55432` test database was unavailable, so destructive integration tests were not run against it or the live database.
