# FinGuard AI Development Roadmap

Submission deadline: **5 January 2027 at 14:00**. Dates below are planning targets, not confirmed work completion. Prioritise the core system and credible experimental evaluation; defer optional functionality if the schedule becomes infeasible.

| Date (planning target) | Phase | Milestone and acceptance gate |
|---|---|---|
| 24 December 2026 | Phase 1 and Phase 1.1 | Foundation, corrections, traceability and validation evidence complete. Formal scope approval remains unconfirmed. |
| 25–26 December 2026 | Phase 2 — Research and dataset engineering | Verify sources, licences, dates, labels and overlap; complete dataset feasibility gate before training or financial-fraud claims. |
| 27 December 2026 | Phase 3 — Machine learning | Run historical SMS baselines with group-aware validation and a frozen test set; preserve measured results and limitations. |
| 28 December 2026 | Phase 4 — Hybrid risk and XAI | Implement validated rule/URL evidence and hybrid risk; produce evidence-linked explanations. |
| 29 December 2026 | Phases 5 and 6 — Backend and database | Implement and test API and persistence; minimise retained message content. |
| 30 December 2026 | Phase 7 — Frontend | Complete core customer analysis flow and accessible result presentation. |
| 31 December 2026 | Phase 8 — Feedback and monitoring | Complete core administrator review and operational metrics; no automatic retraining. |
| 1–2 January 2027 | Phase 9 — Testing and experimental evaluation | Run targeted and end-to-end testing, comparative evaluation and workload measurements. |
| 3 January 2027 | Phase 10 — Docker deployment and final evidence | Verify clean deployment and capture reproducible evidence. |
| 4 January 2027 | Phase 10 — Report and demonstration recording | Finalise the 3,000-word report and record a demonstration no longer than 30 minutes. |
| 5 January 2027, before 14:00 | Phase 10 — Final submission | Verify final ZIP/repository parity, commit identifier or tag, filenames and upload receipt. |

## Current status (Phases 1–7 complete at the local prototype boundary; Phase 8 not started)

Phase 2A source research, Phase 2B data engineering and Phase 2C quality corrections are complete. Phase 3 compared nine grouped-CV historical SMS pipelines and a majority baseline, locked one configuration from validation, evaluated it on the frozen test set, and recorded DVC/evidence outputs. Contemporary IMC25 prediction behavior is descriptive only because label compatibility is unresolved. UCI SMS Spam Collection and the IMC25 smishing artifact were processed with unified duplicate components, deduplicated external cohorts and frozen historical splits. The 2024 SMS Phishing Dataset remains deferred pending data-rights and privacy review. Phase 4 implements the local, development-only hybrid risk/XAI service. Phase 5 adds the local FastAPI API. Phase 6 adds PostgreSQL-backed derived analysis metadata, model provenance, capability-authorised structured feedback, schema migrations, retention and monitoring queries. Phase 7 adds the local React/TypeScript customer-facing application and actual API integration; its frontend tests and fictional API/database demonstrations are recorded in Phase 7 evidence. Administrator authentication, feedback review and metrics remain deferred to Phase 8; Docker deployment, final comparative/system evaluation and submission work remain outstanding. The 40 held-out scenarios remain untouched.

The Phase 7 customer interface was implemented locally on 25 December 2026. Its 30 December roadmap date remains a planning target, not a claim that the original target date was met or changed. No Phase 8 administrator feature or Phase 9 system evaluation has been started.

## Phase gates and dependencies

1. Phase 2 dataset/source feasibility precedes claims or experiments that require the data.
2. Phase 3 freezes historical evaluation partitions before tuning.
3. Phase 4 uses validation-selected thresholds and only compatible ground truth.
4. Phases 5–8 implement only core workflows that can be validated before the deadline.
5. Phase 9 produces genuine results; no synthetic or unlabelled operational data is represented as real-world accuracy.
6. Phase 10 reserves explicit time for evidence, report, recording and final submission.

## Contingency and prioritisation

- If contemporary sources or financial-fraud labels are inadequate, narrow claims to validated SMS classification and financial-risk indicator testing.
- If human participant access/approval is unavailable, use scenario-based validation and disclose limitations.
- Defer optional dashboards, advanced integrations or other Could Have work before cutting core tests, evaluation, report writing or submission verification.
- If a milestone slips, re-scope early; do not fabricate results or omit material limitations.

