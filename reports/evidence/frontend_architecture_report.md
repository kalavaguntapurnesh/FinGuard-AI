# Phase 7 Frontend Architecture Report

## Boundaries

The frontend is a React 18 and TypeScript single-page application built with Vite. It communicates with the existing FastAPI process; the backend remains authoritative for spam classification, static URL evidence, financial indicators, risk categories, recommendations and persistence. No API endpoint or model/risk behavior was added or changed for this phase.

The frontend API service is defined in `frontend/src/services/api.ts`, request/response types in `frontend/src/types/api.ts`, and route composition in `frontend/src/App.tsx`. Page components live in `frontend/src/pages/`; reusable assessment, explanation, risk and feedback components live in `frontend/src/components/`.

## Data flow and state

1. The user enters or selects a fictional example and explicitly submits it from the analysis page.
2. Input length and blank-text checks run before the typed API client posts to `POST /api/v1/analyse`.
3. The client validates the returned structure. Unexpected responses and service errors are rendered as errors, never converted into success-shaped results.
4. The result view presents backend risk, historical spam prediction, financial indicators, offline URL features, model contributions, recommendations and provenance as separate evidence.
5. Optional structured feedback is available only when the response includes a stored analysis ID and transient capability. Consent is required; only supported enum fields are sent.
6. Health/readiness and model/risk metadata drive service status and static informational pages.

Message text and feedback capability are held in transient page/request state only. No browser storage, analytics or frontend logging is used for submitted content. Suspicious URLs are plain text, not active links. The API origin defaults to `http://127.0.0.1:8000`; browser requests are refused for non-loopback origins. This is a local development safeguard, not user authentication or a production perimeter.

## Failure handling

Analysis requests are explicitly submitted, cancellable from the UI and bounded by the backend's 2,000-character input ceiling; text is not silently truncated. HTTP failures, malformed JSON and invalid response structures are surfaced. A model-unavailable response does not render an invented assessment. Readiness degradation and unavailable persistence are distinguished, and feedback controls are suppressed when persistence/capability is unavailable.

## Scope exclusions

There is no admin login, review queue, metrics dashboard, public registration, automatic feedback labeling or automatic retraining. There are no live URL requests, remote API targets, or frontend risk calculations. Authentication, public hosting, deployment hardening, load/capacity validation and Phase 8 administrator workflows remain out of scope.
