# Phase 9 Evaluation Protocol

Protocol frozen: `2026-12-28T15:24:59.430657+00:00`

Held-out scenario evaluation first occurs only after this file, `configs/phase9_evaluation.yaml` and `reports/evidence/phase9_pre_evaluation_freeze.json` exist and are verified.

## Scope

Phase 9 evaluates frozen systems independently. It does not retrain, refit, tune or change any model, threshold, indicator, risk policy or category mapping.

## Tracks

- Track A: reuse locked historical UCI SMS classification evidence.
- Track B: reuse descriptive processed IMC25 prediction summaries.
- Track C: evaluate exactly 40 held-out authored scenarios with the existing frozen approaches.
- Track E8: compare direct service and API outputs for controlled fictional messages.

These tracks are not combined into one accuracy score.

## Held-out protocol

- Source: `data/synthetic/financial_scenarios.csv`.
- Partition: exactly 40 rows with `synthetic_partition=test`.
- Identifiers and template families must be unique/disjoint from development.
- Metadata digest: `689fb0088830e2b67a39df02a5e36b5207c527a6259991e7688101cffcf305bd`.
- The digest covers scenario ID plus template-family metadata only.

Before held-out evaluation:

- Count and validate only partition metadata.
- Verify 40 IDs, 8 template families and disjoint development/test families.
- Freeze outputs and metrics in this protocol.

Held-out text and expected outcomes may be opened only after this protocol freeze record exists.

## Approaches

1. E2 ML-only: fixed ham/low, spam/medium mapping.
2. E3 rules-only: refined text indicator points with 25/55 thresholds, no ML support and no URL points.
3. E4 refined hybrid without URL: refined text indicators plus fixed spam support, URL points disabled.
4. E5 original hybrid: preserved `phase4-refined-risk-v1` implementation and `financial-indicators-v1` configuration.
5. E6 refined hybrid: selected `phase7_2-refined-risk-v1` and candidate indicator catalogue.
6. E7 threat-category mapping: presentation-only descriptive mapping of existing evidence.

Approach E5 is used only if the original implementation can be reconstructed faithfully. Otherwise it is reported unavailable.

## Metrics

For expected and observed risk levels:

- exact agreement, matches, mismatches;
- four-level confusion matrix;
- per-class precision, recall and F1 when each relevant class has support;
- macro F1 with explicit class inclusion;
- high-risk under-escalation total and high-to-medium/low/insufficient splits;
- medium under-escalation and over-escalation;
- low-risk false escalation where low cases exist;
- abstention count/rate and non-abstained coverage;
- Wilson 95% intervals for agreement proportions;
- paired differences and bootstrap intervals where justified;
- matched/unmatched indicator and recommendation coverage.

INSUFFICIENT_EVIDENCE is an abstention, not an ordinal risk level.

Undefined precision/recall/F1 values are reported `N/A`, never as zero or one.

## Risk mapping

- ML-only spam = MEDIUM_RISK; ham = LOW_OBSERVED_RISK.
- Rules-only and hybrid use the existing 25/55 thresholds.
- No test result may change thresholds, weights or deployment configuration.

## Statistical method

Seed: `42`.

Agreement uses n=40, so one exact scenario represents 2.5 percentage points.

Wilson intervals are used for unpaired agreement proportions.

For paired approach differences, family-level resampling is used if at least 8 template families are represented; otherwise paired descriptive differences are reported without broad statistical claims.

## Figures and evidence

Outputs are written under `reports/phase9/`.

No raw held-out message text or live URL values are exported.
