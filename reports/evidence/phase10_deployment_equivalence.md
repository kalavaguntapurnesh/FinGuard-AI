# Phase 10 Deployment Equivalence

## Selected runtime configuration

The live Docker deployment now selects the frozen Phase 7.2 risk and indicator configurations:

- `configs/phase7_2_refined_risk_v1.yaml` — runtime version `phase7_2-refined-risk-v1`, SHA-256 `cb88aa809f0d889ecafd9a37e47cc00e4b1aa3adba7769b068872f26af2a818b`.
- `configs/financial_indicators_phase7_2_candidate.yaml` — runtime version `financial-indicators_phase7_2-candidate-v1`, SHA-256 `7ef5f08b94051db448052599ced856b8bb945d51f40d305be03c0069f512b094`.
- `configs/financial_threat_categories.yaml` — runtime version `financial-threat-categories-v1`, SHA-256 `4a23c0d02828945113c41c6b6e2bc10e42bf03985da96cee7d0c1becf0beaa14`.

The container health/readiness endpoints and live analyses were successful. The API reported the selected risk version; live analyses reported the selected indicator catalogue and category mapping.

## Controlled comparison

All 60 existing Phase 7.2 development fixtures were analyzed by the selected-configuration local service and live container. All structural outputs and classifications matched. Numeric output was compared with a `1e-12` tolerance; the observed tiny floating-point differences were below that bound. The fixtures were development-only; no held-out text or outcomes were used.

## Original-configuration results and provenance

The earlier Phase 10 live run used the Phase 4 risk and indicator paths. Its restart, latency and resource results remain recorded as **original Phase 4 configuration** in `phase10_validation.md`; they are not attributed to the corrected runtime.

Persisted rows are attributable by configuration version and the associated model-version risk checksum. The final audit found 13 original Phase 4 rows linked to hash `c1ce7bad69113ff982c4d095d97e4af9ccb72f4a276f53324fcd419479ba2a20`, and 84 Phase 7.2 rows linked to hash `cb88aa809f0d889ecafd9a37e47cc00e4b1aa3adba7769b068872f26af2a818b`. No mismatched links were found.

All eight protected Phase 9 checksums still match. No model, risk threshold, frozen configuration content or Phase 9 result was changed. This is deployment/configuration equivalence evidence, not a claim of real-world fraud effectiveness or production scalability. See `phase10_validation.md` for operational, workflow and measurement details.
