# Phase 9 Validation Evidence

## Protocol and scope

Protocol freeze: `2026-12-28T15:24:59.430657+00:00`.

Held-out first access: `2026-12-28T15:28:08.746107+00:00`.

The protocol existed before held-out text or expected outcomes were opened. No model, threshold, indicator or category configuration was changed after held-out access.

## Protected integrity

All five required Phase 9 protected artifacts matched their declared SHA-256 values. The original synthetic dataset SHA-256 was also verified as `36bed6d371b738c9cb3e3b0fe83d2f3f54d13624d5d7b738e0c012729dc755a1`. The metadata-only held-out digest matched `689fb0088830e2b67a39df02a5e36b5207c527a6259991e7688101cffcf305bd`.

## Held-out result

Exactly 40 scenarios were evaluated.

Expected distribution:

- HIGH_RISK: 7
- MEDIUM_RISK: 4
- LOW_OBSERVED_RISK: 19
- INSUFFICIENT_EVIDENCE: 10

| Approach | Agreement | Denominator | High under-escalation |
|---|---:|---:|---:|
| E2 ML-only | 20 | 40 | 7/7 |
| E3 rules-only | 21 | 40 | 3/7 |
| E4 hybrid no URL | 19 | 40 | 3/7 |
| E5 original hybrid | 19 | 40 | 7/7 |
| E6 refined hybrid | 19 | 40 | 3/7 |

E3 led by two correctly assessed scenarios over E6. E6 did not outperform refined rules-only. E6 tied E5 and E4 on exact agreement. The held-out test is authored synthetic evidence, not real-world financial-fraud accuracy.

## Uncertainty

Agreement Wilson 95% intervals:

- E2: [35.20%, 64.80%]
- E3: [37.50%, 67.06%]
- E4: [32.94%, 62.50%]
- E5: [32.94%, 62.50%]
- E6: [32.94%, 62.50%]

The n=40 sample and eight template families limit broad statistical interpretation.

## Outcome

Phase 9 is complete at the synthetic held-out and local system-validation boundary. It is not evidence of real-world fraud prevention effectiveness. Phase 9.1 and Phase 10 were not started.

## Automated and regression verification

- Dummy Phase 9 metric tests: 5 passed.
- Complete Python/PostgreSQL suite: 117 passed, 31 warnings.
- Frontend: 15 passed.
- Frontend lint: passed.
- Frontend production build: passed.
- `pip check`: no broken requirements.
- `git diff --check`: passed.
- DVC status: existing Phase 4 development dependencies/outputs are changed; no DVC reproduction or model-training stage was run.

## System validation

The live loopback workflow completed a fictional customer analysis, consented feedback submission, administrator login, feedback review, dashboard refresh and logout. The actual customer response was medium risk with 45/100, spam prediction, four recommendations and two observed category IDs. Persistence was successful. The pending feedback count changed from 1 to 0 after review.

## Evidence hashes

- `results_summary.json`: `d1b409f68c3dc35528dd00311172eea0dc8a499432f5f421c31632b087ba4157`
- `heldout_predictions.csv`: `0aab16ef76ab4d8c2d46c2048d9b3e3cd42f292f23674aeb6282bfbc687f87bf`
- `risk_confusion_matrices.json`: `2b01ac6effae6af5222d6fa0276b86ff7ef83f13770adbd0d61407fe61f73894`
- `heldout_error_analysis.csv`: `3b56d6152e63395b2ec1f0588ee8b5123d1b80a24ef4a291848b0990d791271a`

## Targeted saved-output verification

### Four-class confusion matrices

All five full matrices are reproducible from `reports/phase9/tables/heldout_predictions.csv` and are stored in `results_summary.json` and `risk_confusion_matrices.json`.

They are not reproduced inline here because the saved matrix files already preserve every expected/observed cell.

### Exact agreement uncertainty

- E2: 20/40, 50.0%, Wilson 95% [35.20%, 64.80%].
- E3: 21/40, 52.5%, Wilson 95% [37.50%, 67.06%].
- E4: 19/40, 47.5%, Wilson 95% [32.94%, 62.50%].
- E5: 19/40, 47.5%, Wilson 95% [32.94%, 62.50%].
- E6: 19/40, 47.5%, Wilson 95% [32.94%, 62.50%].

No paired bootstrap uncertainty estimate was produced. The saved paired table contains only correct-count differences and no confidence interval. This is a missing deliverable, not a zero or fabricated interval.

### Paired comparisons

The exact saved paired counts are:

- E3 versus E4: 21 correct versus 19 correct, difference -2 for E4 minus E3.
- E4 versus E6: 19 versus 19, difference 0.
- E5 versus E6: 19 versus 19, difference 0.
- E3 versus E6: 21 versus 19, difference -2 for E6 minus E3.

### Per-class metrics

The complete saved metrics show:

| Approach | HIGH | MEDIUM | LOW | INSUFFICIENT |
|---|---|---|---|---|
| E2 | P/R/F1 N/A/0.00/N/A | P 0.25/R 0.25/F1 0.25 | P 0.5278/R 1.00/F1 0.6909 | P/R/F1 N/A/0.00/N/A |
| E3 | P/R/F1 0.5714/0.5714/0.5714 | P 0.00/R 0.00/F1 N/A | P 0.5484/R 0.8947/F1 0.6800 | P/R/F1 N/A/0.00/N/A |
| E4 | P/R/F1 0.5000/0.5714/0.5333 | P 0.00/R 0.00/F1 N/A | P 0.5714/R 0.6316/F1 0.6000 | P/R/F1 0.3000/0.3000/0.3000 |
| E5 | P 0.00/R 0.00/F1 N/A | P 0.2857/R 0.5000/F1 0.3636 | P 0.5313/R 0.8947/F1 0.6667 | P/R/F1 N/A/0.00/N/A |
| E6 | P/R/F1 0.5714/0.5714/0.5714 | P 0.00/R 0.00/F1 N/A | P 0.5455/R 0.6316/F1 0.5854 | P/R/F1 0.3333/0.3000/0.3158 |

N/A means no defined positive prediction or no support; it is not a zero score.

### Recommendation and indicator coverage

- Original recommendations: 30/49 matched (61.22%).
- Refined recommendations: 36/49 matched (73.47%).
- Original indicators: 3/5 mapped held-out indicator occurrences (60.00%).
- Refined indicators: 3/5 mapped held-out indicator occurrences (60.00%).

The indicator totals are sparse held-out mappings and must not be interpreted as complete evidence coverage.

### Category evaluation

Independent held-out category labels are unavailable. Therefore category classification accuracy is not computed.

Saved category results:

- 9/40 scenarios have observed categories.
- 31/40 have no observed category.
- 2/40 scenarios are multi-category.
- Bank impersonation 1
- Financial phishing 7
- Account restriction 2
- Credential/OTP theft 1

Category mapping latency: median 0.0059 ms, P95 0.03023 ms.

### End-to-end and decision-support validation

Saved live HTTP validation:

- Analysis completed.
- Spam/ham prediction: spam.
- Risk: medium at 45/100.
- Persistence: stored.
- Four recommendations returned.
- Bank impersonation and financial phishing categories returned.
- Consent-based feedback submitted.
- Administrator review changed status to reviewed with inconclusive outcome.
- Pending feedback changed 1 to 0.
- Logout succeeded.

This establishes a functional workflow, not human participant decision-making benefit or real-world advice effectiveness.

### Research questions and hypotheses

- RQ1/H1: Supported for historical SMS classification; E08 was strong on frozen UCI evidence. H1 is not a contemporary financial-fraud conclusion.
- RQ2/H2: Inconclusive. IMC25 remains label-incompatible and descriptive.
- RQ3/H3: Not supported on held-out synthetic evidence. Refined hybrid 19/40 did not outperform rules-only 21/40.
- RQ4/H4: Inconclusive for human understandability; technical explanation availability was verified but participant usability was not conducted.
- RQ5/H5: Mixed/inconclusive. Local tests, HTTP workflow and persistence passed; concurrent scalability, production readiness and real-world reliability were not established.

### Two high-to-low outcomes

The two E6 high-to-low outcomes are:

- `FIN-SYN-06-02`: expected high, E6 low observed.
- `FIN-SYN-06-05`: expected high, E6 low observed.

`FIN-SYN-06-06` is not a high-to-low result: it is high-to-insufficient. It is abstention plus retained expected high, and must not be counted as a severity-level low outcome.

Severity under-escalation:

- E6 total: 3/7.
- 2 high-to-low.
- 1 high-to-insufficient.
- No high-to-medium.

Abstention:

- E6 explicitly abstained 9/40, coverage 31/40.
- Abstentions are separate from high-to-low severity under-escalation.

### DVC warning

`dvc status --json` reports only:

- `phase4_development_evaluation`: modified Phase 4 Python dependencies.
- `phase4_1_development_validation`: modified Phase 4.1 Python dependencies and modified `reports/phase4_1`.

The DVC lock records old hashes for those dependency and output paths. Phase 7.2/7.3/8/9 source changes are not part of those old Phase 4 stage dependency sets, so DVC did not mark those stages as dependencies or outputs.

The warning does not affect frozen Phase 9 because:

- Phase 9 uses its own saved predictions and frozen protected checksums.
- No Phase 9 result depends on rerunning the Phase 4 DVC stage.
- The warning is stale tracking information for prior Phase 4 stages.
- No DVC reproduction was run and no lock/output was overwritten.

This DVC warning indicates that those prior Phase 4 stages are not reproducibly current under the present workspace content. It does not invalidate the separately verified Phase 9 saved predictions.

## Missing deliverables

Missing from the saved Phase 9 evidence:

- Paired bootstrap confidence intervals.
- A separate held-out category ground-truth label set.
- Human-participant decision-support usability and decision outcomes.
- Production concurrent scalability and browser-end-to-end latency matrix.
- Formal Phase 9.1 requirements audit.

No result is fabricated for these missing deliverables.

## Acceptance status

Verified: protocol freeze, protected hashes, Track A reuse, Track B descriptive limits, exactly 40 held-out scenarios, approach comparisons, uncertainty and missing-class handling, under/over-escalation, coverage, category evaluation, end-to-end workflow, regression tests and integrity.

Not evaluable: real-world financial-fraud accuracy, participant decision-making effectiveness and production scalability.
