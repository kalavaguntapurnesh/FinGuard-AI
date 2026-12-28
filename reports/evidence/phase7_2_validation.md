# Phase 7.2 Validation Evidence

## Scope

Phase 7.2 refined the separate financial-risk heuristic only. It did not retrain or replace the historical SMS classifier, change the 0.5 classification threshold, inspect held-out scenarios, or run frozen UCI test evaluation.

## Integrity verification

| Artifact | SHA-256 | Result |
|---|---|---|
| Historical model | `c4ecdb4a09a260c74819baea567d145118a639e3756c3b0de151c1f7c46fce6d` | Match |
| Frozen UCI test CSV | `10dd4462990e51d128311c06dc77f8c1ebf22105038e0b266c1f5614c7913c84` | Match |
| Original indicator catalogue | recorded in Phase 7.2 selection evidence | Unchanged |
| Original risk configuration | `c1ce7bad69113ff982c4d095d97e4af9ccb72f4a276f53324fcd419479ba2a20` | Match |
| Development scenario CSV | `36bed6d371b738c9cb3e3b0fe83d2f3f54d13624d5d7b738e0c012729dc755a1` | Match |

The original risk configuration remains reproducible and unchanged.

## Development evidence

| Metric | Original 60 | Refined 60 | Denominator |
|---|---:|---:|---:|
| Exact agreement | 21 | 54 | 60 |
| High-risk under-escalation | 32 | 0 | 49 expected high |
| High-to-medium | 19 | 0 | 49 expected high |
| High-to-low/abstain | 13 | 0 | 49 expected high |
| Supplementary exact agreement | 18 | 20 | 20 |

The 49 original 60-cohort expected-high scenarios are preserved in the denominator.

## Ablation

| Configuration | Exact agreement | Denominator |
|---|---:|---:|
| ML-only original mapping | 3 | 60 |
| Rules-only original | 21 | 60 |
| Rules-only refined | 53 | 60 |
| Hybrid excluding URL original | 23 | 60 |
| Hybrid excluding URL refined | 52 | 60 |
| Complete original hybrid | 21 | 60 |
| Complete refined hybrid | 54 | 60 |

ML-only spam classification is not a financial-fraud probability or equivalent financial-risk prediction.

## Supplementary evidence

The refined configuration preserved all 16 authored low-risk cases and all 4 ambiguity/insufficient-evidence cases in the supplementary development cohort. This is authored development evidence, not human-reviewed or real-world ground truth.

## Automated tests

PostgreSQL migration lifecycle: PASS. The existing isolated loopback `finguard_test` database passed upgrade, downgrade and re-upgrade; all application tables, foreign keys and raw-content-column checks passed.
PostgreSQL integration suite: 9 passed.
Focused API and risk tests: 44 passed.
Complete Python suite: 92 passed, 31 warnings. No failures or skipped tests.

The PostgreSQL setup errors observed before the database was started are resolved. The test database is separate from the development and production databases and ends in `_test`.

## Guard verification

- No held-out scenario message or outcome was inspected or evaluated.
- No external Phase 7.1 data was used for tuning.
- No historical model retraining or TF-IDF fitting occurred.
- No historical threshold change occurred.
- No DVC reproduction was run.

## Memorisation review

The two Phase 7.2 configuration files contain no scenario identifiers, exact development message text, held-out scenario identifiers or exact challenge strings. Candidate changes use generic pattern categories, evidence groups and bounded combination bonuses.

## Remaining six development mismatches

The refined configuration has six mismatches among 60 development scenarios:

1. `FIN-SYN-00-09`: expected medium, observed low, score 10. The text is an institution/urgency claim but contains no stronger verification request or payment/credential evidence.
2. `FIN-SYN-02-05`: expected medium, observed low, score 22. A security-review/urgency pattern remains below the medium threshold in the candidate; this is a development under-escalation still below medium, not a high-risk under-escalation.
3. `FIN-SYN-02-09`: expected medium, observed high, score 55. Account-action threat plus urgency is intentionally combined at a stronger score; the “login scare” scenario is an implementation over-escalation and an ambiguous authored expectation.
4. `FIN-SYN-03-01`: expected medium, observed high, score 100. A card-purchase reply/SMS approval is combined with account-action and reply evidence, plus the historical spam contribution. This is a strong combination over-escalation under the authored medium category.
5. `FIN-SYN-03-05`: expected medium, observed high, score 70. The message mixes a completed transaction notice with urgency and SMS cancellation/approval language. The candidate treats the cancellation action combination strongly; this remains an ambiguous mixed-context case.
6. `FIN-SYN-04-08`: expected medium, observed high, score 70. Refund/deposit/payment and money-movement/advance-fee evidence are combined strongly. The authored expectation was medium, while the candidate applies a defensive high-risk combination.

There are four medium-to-high over-escalations and two medium-to-low under-escalations. There are no high-to-medium, high-to-low or high-to-abstain outcomes.

## Coverage and abstention

- Development indicator coverage: 104/113 mapped occurrences, 92.04%.
- Development recommendation coverage: 85/103 authored recommendation occurrences, 82.52%.
- Development abstention: 0/60.
- Development low-risk over-escalation to high: 0/60 authored low-risk rows. The original development set has no authored low-risk class and this metric is interpreted only through the supplementary cohort.
- Supplementary agreement: 20/20.
- Supplementary low-risk rows: 16/16 remained low observed risk.
- Supplementary insufficient/ambiguous rows: 4/4 remained insufficient evidence.
- Supplementary low-risk-to-high false escalation: 0/16.

## Ablation comparison

- Candidate refined hybrid: 54/60.
- Candidate refined rules-only: 53/60.
- Candidate refined hybrid outperforms refined rules-only by exactly one development scenario.
- Candidate hybrid-without-URL: 52/60.
- Candidate ML-only mapping: 3/60.
