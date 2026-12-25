# Phase 2C Exploratory Analysis Findings

Aggregate figures and tables were generated from the processed and prepared datasets by `scripts/generate_eda.py`. Raw SMS text and live suspicious links are not included in figures or tables.

## Key findings

- UCI cleaned class distribution: 4,501 ham and 609 spam.
- IMC25 source language labels identify 22,078 English records.
- IMC25 source category labels identify 15,277 banking records overall and 10,495 English-banking records.
- Deduplicated English IMC25 cohort: 11,163 records; English-banking subset: 3,916 records.
- English exclusions reconcile as 1 empty category, 2,163 mixed-category component records, 5,969 exact duplicate records and 2,782 near-duplicate records.
- UCI and IMC25 exact normalized cross-overlap: 0 records.
- UCI and IMC25 near-duplicate cross-overlap: 0 records.
- Historical split sizes and class distributions are documented in `dataset_split_report.md`.
- The synthetic scenario set contains 100 records across 10 scenario categories.

## Phase 2C corrected findings

- UCI cleaned split: train 3,577; validation 766; test 767.
- Deduplicated English IMC25 cohort: 11,163.
- Deduplicated English-banking cohort: 3,916.
- Synthetic development/test: 60/40.
- Synthetic cross-partition exact and near overlap: 0/0.
- Historical frozen test SHA-256 differs from the recovered Phase 2B file; see `dataset_split_report.md`.

## Eligibility

The English and English-banking IMC25 cohorts are contemporary positive-smishing candidates only. The source category is not a verified financial-fraud label and no representative legitimate-banking negative cohort was identified. Track C remains unevaluated.
