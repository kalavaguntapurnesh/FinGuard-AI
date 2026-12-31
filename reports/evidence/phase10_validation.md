# Phase 10 Validation Evidence

## Live Docker environment

- The original-configuration deployment was verified on 2026-12-30 UTC. Docker Desktop 4.102.0, Docker Engine 29.10.1 and Docker Compose v5.8.1 were available.
- The ignored `.env` supplies `POSTGRES_PASSWORD`; the secret was never displayed or recorded. `docker compose -f compose.yaml config --quiet` passed.
- Backend and frontend images were built; the original image sizes were 1,387,715,560 bytes and 74,085,161 bytes. Alembic completed at revision `20261228_0003`.
- The named `finguard-ai_finguard_postgres` volume was preserved. No volume removal or destructive database reset was performed.
- Current application URL: <http://127.0.0.1:8080>. At final verification the PostgreSQL, backend and frontend containers were running and healthy; `/health` returned `alive` and `/ready` returned `ready`.
- Compose now selects `configs/phase7_2_refined_risk_v1.yaml` and `configs/financial_indicators_phase7_2_candidate.yaml`. The live risk endpoint reports `phase7_2-refined-risk-v1`; successful live analyses report catalogue `financial-indicators-phase7_2-candidate-v1` and category mapping `financial-threat-categories-v1`.
- The Phase 7.3 mapping remains `configs/financial_threat_categories.yaml`. All eight Phase 9 result checksums were re-verified after correction; the frozen configuration contents and historical Phase 9 results were not modified.

## Configuration equivalence

- Compared 60 existing Phase 7.2 development fixtures between the selected-configuration local analysis service and the containerised application. All 60 output structures and classifications matched; floating-point score differences were within `1e-12`.
- The comparison used development fixtures only. Held-out scenario text and outcomes were not read or used for configuration selection.
- The original Phase 4 and selected Phase 7.2 records remain distinguishable by `risk_configuration_version` and their joined `model_versions.risk_configuration_sha256`. Final database audit: 13 Phase 4 records point to the original Phase 4 hash; 84 Phase 7.2 records point to the selected hash. No provenance mismatch was found.

## Customer and administrator workflows

- Fictional customer analysis, persistence, consented feedback, and the full administrator login/dashboard/review/logout/token-revocation workflow were verified after selecting the Phase 7.2 configuration and before the final provenance-only backend rebuild. The validation administrators were deactivated afterward. The rebuild changed selected-risk provenance propagation, not administrator routes.
- On the final image, unauthenticated requests to admin overview, category analytics and feedback returned HTTP 401; an invalid login returned HTTP 401. The selected-configuration warm-analysis run also completed successfully against the final image.
- The focused backend API suite passed (29 tests) after the loader change. A rerun of the focused local administrator pytest module was attempted but could not initialize its separate test database at `127.0.0.1:55432`; it did not use or alter the live deployment database. The prior live administrator workflow remains the evidence for authenticated review.
- Final persistent counts: 97 analyses (13 original Phase 4 and 84 selected Phase 7.2), 2 feedback records and 2 inactive validation administrators; there are no active administrators.
- Genuine application screenshots from the live workflow are saved at `reports/phase10/screenshots/phase10_customer_analysis.png` and `reports/phase10/screenshots/phase10_admin_login.png`. They contain fictional demonstration content and no credentials.

## Restart persistence and measurements

The original Phase 4 deployment measurements are retained here as historical results and are not measurements of the corrected configuration:

| Original Phase 4 configuration | Measurement |
|---|---:|
| Normal restart to healthy and ready | 16.65 s |
| Warm `GET /ready`, 30 requests | median 22.90 ms; P95 41.00 ms; min 13.40 ms; max 45.91 ms |
| Warm analysis, 10 fictional requests | median 46.74 ms; P95 67.02 ms; min 44.85 ms; max 67.02 ms |

After the Phase 7.2 configuration and provenance changes, a fresh warm timing pass was run against the final backend image through the published frontend/Nginx path:

| Selected Phase 7.2 configuration | Measurement |
|---|---:|
| Warm `GET /ready`, 30 requests | median 7.24 ms; P95 29.53 ms; min 4.34 ms; max 29.89 ms |
| Warm analysis, 10 fictional requests | median 12.53 ms; P95 24.51 ms; min 11.26 ms; max 24.51 ms |

The final ten analysis probes are included in the 84 selected-configuration database rows. The previous restart-persistence test verified unchanged row counts across a normal restart; the PostgreSQL volume remains attached.

Resource snapshots are point-in-time observations, not load or scalability tests:

| Configuration and snapshot | Backend | Frontend | PostgreSQL |
|---|---:|---:|---:|
| Original Phase 4 | 0.24% CPU / 146.9 MiB | 4.56% / 14.41 MiB | 0.06% / 22.62 MiB |
| Final selected Phase 7.2 image | 0.16% CPU / 151 MiB | 0.00% / 13.03 MiB | 0.01% / 49.79 MiB |

## Protected artifacts

Every checksum declared by `reports/phase9/results_summary.json` matched:

| Artifact | SHA-256 |
|---|---|
| Historical model | `c4ecdb4a09a260c74819baea567d145118a639e3756c3b0de151c1f7c46fce6d` |
| Frozen historical test | `10dd4462990e51d128311c06dc77f8c1ebf22105038e0b266c1f5614c7913c84` |
| Original indicator catalogue | `f5abcc0c8d9c32f4954e955a20fd425b524ca8c3f446e227db2414a58a789b6d` |
| Original risk configuration | `c1ce7bad69113ff982c4d095d97e4af9ccb72f4a276f53324fcd419479ba2a20` |
| Phase 7.2 candidate indicator catalogue | `7ef5f08b94051db448052599ced856b8bb945d51f40d305be03c0069f512b094` |
| Phase 7.2 refined risk configuration | `cb88aa809f0d889ecafd9a37e47cc00e4b1aa3adba7769b068872f26af2a818b` |
| Synthetic scenario dataset | `36bed6d371b738c9cb3e3b0fe83d2f3f54d13624d5d7b738e0c012729dc755a1` |
| Phase 7.3 threat-category mapping | `4a23c0d02828945113c41c6b6e2bc10e42bf03985da96cee7d0c1becf0beaa14` |

No original Part 1 requirement, historical model, Phase 9 experimental result, frozen configuration content, threshold or risk-engine behavior was changed. No training or tuning was run.

## Acceptance and scope

**LIVE_DEPLOYMENT_VERIFIED_WITH_LIMITATIONS.** The corrected Docker runtime loads the selected Phase 7.2 risk and indicator artifacts and the Phase 7.3 category mapping. The 60-case development-fixture comparison matched. The earlier Phase 4 timings and resource values remain explicitly labeled as original-configuration results. Measurements do not establish production scalability or real-world fraud performance. Phase 10.1 and later phases have not started.
