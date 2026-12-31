# Part 1 Traceability

The original Part 1 SMS classification baseline is a **mandatory component** of FinGuard AI: SMS spam classification using TF-IDF and conventional machine-learning models. The project extends this foundation into financial-fraud risk assessment; extension work must not replace or omit the baseline.

Formal approval status is **unconfirmed**. No individual Part 1 requirement identifier or professor approval is assumed. Exact original requirements must be extracted from the submitted Part 1 report and mapped before the implementation scope is treated as academically compliant. The report has not yet been transcribed into this matrix. This document is a continuity map, not proof of authorisation.

| FinGuard area | Original Part 1 continuity | Extension | Academic compliance status |
|---|---|---|---|
| SMS classification (mandatory baseline) | UCI SMS Spam Collection, TF-IDF, NB/SVM | Logistic Regression and character TF-IDF comparisons | Proposed, original requirement details pending extraction |
| Explainability | Explainable AI for SMS classification | Evidence-linked financial and URL explanations | Proposed |
| Reproducibility | DVC, MLflow and pinned training | Broader dataset and system reproducibility | Proposed |
| API | FastAPI | Hybrid risk API; feedback remains future work | Phase 5 local analysis, health, readiness, model-info and risk-info routes implemented; exact original requirement mapping still pending |
| Deployment | Docker | Docker Compose, monitoring and database | Proposed |
| New domain assessment | Not part of original baseline | Financial fraud, phishing and static URL indicators | Substantial-departure risk to document |

The Part 1 assessment brief remains subject to verification. The substantial-departure academic compliance risk is unresolved; departures must be disclosed and formal confirmation sought through the appropriate academic process.

## Phase 4 continuation

Phase 4 preserves the mandatory SMS classification component and adds a separate financial-risk indicator/XAI layer. The locked E08 historical classifier remains unchanged. No hybrid result is represented as a replacement for or proof of the original SMS baseline. Formal approval and exact Part 1 requirement extraction remain outstanding.

## Phase 5 continuation

The local API integrates the Phase 4 service without changing its model, threshold or frozen risk policy. It is an implementation contribution to the integrated AI artefact, not evidence that exact Part 1 API requirements or formal academic approval have been confirmed. At the end of Phase 5, database, frontend and remaining integrations were deferred; Phase 6 added local persistence and Phase 7 added the customer frontend.

## Phase 7 continuation

The Phase 7 customer interface presents the existing SMS-spam baseline separately from financial-risk indicators and the backend hybrid outcome. It neither replaces nor retrains the original classifier. This integration does not resolve the academic compliance risk: formal approval remains unconfirmed, and exact original Part 1 requirements still need extraction from the submitted report. Administrator features remain explicitly deferred to Phase 8.

## Phase 7.2 continuation

Phase 7.2 refined only the separate financial-risk heuristic using 60 original and 20 supplementary development scenarios. It did not retrain or replace the locked SMS classifier, change the 0.5 threshold, inspect held-out scenarios or alter any Part 1 requirement identifier or acceptance criterion. The original risk configuration remains reproducible; the selected refined configuration is separately versioned for future evaluation.

## Phase 7.3 continuation

Phase 7.3 adds only presentation-layer financial threat categories derived from existing matched indicators. It does not change the classifier, TF-IDF, threshold, historical result, risk index, risk level or any Part 1 requirement.

## Phase 8 continuation

Phase 8 adds authentication, monitoring and human feedback review around the existing system without changing Part 1 model or requirement behavior.

## Phase 9 continuation

Phase 9 independently evaluates the frozen historical, contemporary and synthetic held-out evidence. It does not retrain or tune the classifier/risk engine or alter original requirement identifiers and acceptance criteria.

## Phase 9.1 continuation

Phase 9.1 performs a requirement-by-requirement verification of FR-01, FR-02, FR-03, MR-01, MR-02, NFR-01, NFR-02, NFR-03, NFR-04 and NFR-05. Actual evidence determines PASS, PARTIALLY_VERIFIED, FAIL or NOT_VERIFIED. No original acceptance criterion is changed. FR-01 and FR-03 remain partially verified where original corpus denominators are unavailable; NFR-02 remains partial outside the original Colab CPU environment; NFR-03 is partial until the original invalid corpus is recovered; NFR-04 remains partial while prior Phase 4 DVC lock drift exists; NFR-05 is partial pending formal privacy/security assurance.

## Phase 10.1 continuation

Phase 10.1 adds Docker-on-Windows concurrent HTTP evidence for the frozen running configuration. It does not change FR/MR/NFR identifiers or acceptance criteria. The 1/5/10-client matrix, 560 measured requests, zero errors/timeouts, CPU stop condition and P95 observations are recorded under `reports/phase10_1/`.

NFR-02 remains partially verified: the local Docker P95 was below 1 second at each tested level, but the evidence is not the original Colab CPU environment and capacity at 25/50 clients was not established. The separately blocked test-database endpoint is disclosed honestly; live destructive integration testing was not performed.

## Phase 10.2 continuation

Phase 10.2 adds controlled local database, model, backend, authentication, payload and privacy-failure evidence. It does not alter original Part 1 requirement identifiers or acceptance criteria. Database-best-effort degradation, required-persistence isolation, invalid-model startup failure and backend recovery are documented under `reports/phase10_2/`.

The existing `NFR-02`/reliability evidence remains partial; local recovery and safe-failure behavior do not establish production failover or formal security certification.

## Phase 11 continuation

Phase 11 reconfirmed the 4-PASS/6-PARTIALLY_VERIFIED/0-FAIL/0-NOT_VERIFIED requirement matrix without changing acceptance criteria. Fresh Python/Node installation, Docker builds, isolated PostgreSQL migration and least-privilege integration tests, DVC/MLflow status and submission evidence are linked under `reports/phase11/`.

