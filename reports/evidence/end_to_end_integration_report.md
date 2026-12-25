# Phase 7 End-to-End Integration Evidence

## Environment and method

The browser application ran at `http://127.0.0.1:5173`, using the local FastAPI service at `http://127.0.0.1:8000` and the existing PostgreSQL development database. Both services were loopback-bound. The database volume and existing migrations were reused; no service was recreated. All submitted content was fictional, and any example URL used the reserved `.example.com` domain. No embedded URL was visited or resolved.

## Live checks

- The browser loaded the overview and analysis pages and queried `/health`, `/ready`, `/api/v1/model/info` and `/api/v1/risk/info`.
- The actual `GET /ready` response was HTTP 200 with `ready` status and `available` model, risk-engine, database and persistence components.
- Browser-to-API-to-database analysis completed with HTTP 200 and a persisted derived result. The UI showed the backend's returned risk category, historical SMS spam/ham output, static URL evidence, explanation, recommendations and provenance without changing the decision.
- The visible “Suspicious account notice” fictional example produced a **medium-risk** category and **spam** historical classification for this specific input. This is a functional demonstration only, not a fraud label or performance measurement.
- Consented structured-feedback submissions returned HTTP **202** and the UI displayed “received for human review.” The submitted payload contained bounded feedback fields and consent, not the SMS body or a free-text comment. Demo feedback metadata remains in the local development database for later human review; it is unverified and was not used for model evaluation or retraining.
- A separate short fictional message produced the actual `INSUFFICIENT_EVIDENCE` abstention response with a null risk index; the capture is `reports/phase7/screenshots/insufficient-evidence.png`.
- Existing Phase 7 demonstrations exercised eight additional fictional message types, with UI outputs compared to actual API outputs: account-suspension, credential-phishing, payment-request, transaction-notification, OTP-warning, ordinary personal, ambiguous short text and malformed-URL cases. Their outcomes are recorded as integration checks, not accuracy evidence.
- Local CORS preflight and frontend requests succeeded during the integration run. Backend API tests also cover static URL handling without outbound network access.

## Captures

Screenshots under `reports/phase7/screenshots/` show the overview, actual analysis/evidence view, insufficient-evidence state, consent form and success confirmation, performance summary, processing explanation, privacy page, about page and narrow viewport.

## Limits

This is a small set of local functional demonstrations with fictional text. It does not establish end-user acceptance, a fraud ground-truth label, representative accuracy, load capacity, production security or availability. Frontend error/degraded behavior was exercised with test doubles; no live process outage was injected in this run.
