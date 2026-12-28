# Phase 7.3 Validation Evidence

## Integrity

| Artifact | SHA-256 |
|---|---|
| Historical model | `c4ecdb4a09a260c74819baea567d145118a639e3756c3b0de151c1f7c46fce6d` |
| Frozen UCI test | `10dd4462990e51d128311c06dc77f8c1ebf22105038e0b266c1f5614c7913c84` |
| Selected Phase 7.2 risk configuration | `cb88aa809f0d889ecafd9a37e47cc00e4b1aa3adba7769b068872f26af2a818b` |
| Selected Phase 7.2 indicator catalogue | `7ef5f08b94051db448052599ced856b8bb945d51f40d305be03c0069f512b094` |
| Phase 7.3 category mapping | `4a23c0d02828945113c41c6b6e2bc10e42bf03985da96cee7d0c1becf0beaa14` |

The earlier catalogue checksum in the completion report was a reporting typo. Recalculation confirms `7ef5f08b94051db448052599ced856b8bb945d51f40d305be03c0069f512b094`; the apparent malformed checksum was not added to repository evidence.

## Scope

Phase 7.3 adds deterministic presentation-only categorisation. It does not add detection rules, modify points or thresholds, retrain the classifier or evaluate held-out scenarios.

## Development verification

| Measure | Result | Denominator |
|---|---:|---:|
| Original development exact risk agreement | 54 | 60 |
| Supplementary exact agreement | 20 | 20 |
| High-risk under-escalation | 0 | 49 |
| Original development no-category outcomes | 3 | 60 |
| Original development multi-category outcomes | 34 | 60 |
| Supplementary no-category outcomes | 20 | 20 |
| Supplementary low-risk false escalation to high | 0 | 16 |
| Category mapping median overhead | 0.0228 ms | 60 calls |
| Category mapping P95 overhead | 0.0380 ms | 60 calls |

Category distribution and scenario-level evidence are in `reports/phase7_3/`.

## Risk regression

Spam labels, financial risk indices, risk levels and existing recommendations were compared through the same Phase 7.2 candidate service. The category component adds no score or recommendation changes. Exact Phase 7.2 development and supplementary agreement remain unchanged.

## Automated testing

- Phase 7.3 category, Phase 4 risk and API tests: 47 passed.
- Complete Python/PostgreSQL suite: 99 passed, 31 warnings.
- Frontend tests: 14 passed.
- Frontend lint: passed.
- Frontend production build: passed.
- Genuine local customer screenshot: `reports/phase7_3/screenshots/phase7_3_category_results.png`.
- Updated OpenAPI schema: `reports/phase7_3/openapi.json`.

## Guard verification

- No held-out scenario message or expected outcome was inspected or evaluated.
- No historical partition or model threshold changed.
- No selected Phase 7.2 configuration or catalogue changed.
- No DVC reproduction or model training occurred.
- No live URL access occurred.
