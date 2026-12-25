# Phase 2A Dataset Feasibility Report

Inspection date: 24 December 2026. Counts were computed locally by `scripts/inspect_datasets.py`. No model was trained, no vectorizer was fitted, and no final split was created.

## Observed dataset characteristics

### UCI SMS Spam Collection

- 5,574 records; 4,827 ham and 747 spam; two fields; no missing parsed labels/text.
- 415 repeated normalized message rows; 5,159 distinct non-empty normalized text hashes.
- A conservative static text-pattern scan found a URL-like string in 108 rows. This count does not validate URLs and did not trigger any network request.
- UCI ham means non-spam in this corpus; it is not a legitimate-banking label.

### IMC25 Smishing artifact

- `final_dataset_output.csv`: 33,869 records, 12 columns, 145,117 empty cells across all fields. The `text` field was non-empty for all 33,869 records.
- `scam_type` counts: banking 15,277; delivery 3,810; government 3,248; telecom 2,226; others 6,922; spam 1,710; wrong number 332; hey mum/dad 263; 81 empty/unrecognized values are aggregated as `other_or_redacted` in the summary.
- 9,111 repeated normalized text rows and 24,758 distinct normalized text hashes.
- A conservative static URL-pattern scan found 246 text rows. This is not URL validation or a security verdict.
- The source CSV has sender/network metadata and no explicit campaign-id column. `sender_id` is not treated as a verified campaign grouping key.
- The separately published headerless `time_day.csv` has 9,432 weekday/time-of-day records; it is not a dated SMS-message table.

### Overlap and unacquired data

- Exact cross-source normalized message-hash overlap between UCI and IMC25: 0. Normalization was NFKC, casefolding and whitespace collapse, followed by SHA-256; no record text was emitted.
- Near-duplicate, campaign-level, source-level and semantic overlap analysis has not been performed.
- The 2024 SMS Phishing Dataset is deferred pending data-rights and privacy review; no local count or label inventory exists for it.

## Experimental eligibility

1. **Track A:** UCI supports the historical ham/spam baseline after duplicate-aware grouping. The source has no campaign IDs, so duplicate groups must be built before partitioning. The frozen test split and all thresholds remain uncreated.
2. **Track B:** IMC25 is documented as a smishing dataset and contains source-defined scam types. Its `scam_type` values are subtypes, not proof of a binary financial-fraud/not-fraud target. A positive-only detection evaluation is possible only after label compatibility and eligible-record definitions are explicitly confirmed. Do not compute overall accuracy, false-positive rate or precision from a positive-only cohort.
3. **Track C:** The local sources do not provide compatible legitimate-banking and financial-fraud outcomes on identical eligible records. In particular, UCI ham is not legitimate banking, and IMC25's `banking` category is not a verified negative/positive financial-risk target. ML-only, rule-only, hybrid and static-URL ablation comparisons are currently infeasible. FinGuard-500 has no records and was not synthesized.

## Feasibility decision

The mandatory historical SMS classification baseline is feasible. A contemporary positive-smishing check is conditional on a documented label-compatibility decision. A binary financial-fraud risk experiment is **not currently supported by sufficient compatible labels**. Unless approved, independently verified banking examples with suitable positive and negative outcomes become available, narrow claims to validated SMS classification and financial-risk indicator testing; do not fabricate results.

## Privacy and reproducibility limitations

Raw SMS and source metadata remain local and Git-ignored. Reports suppress raw messages, URL values, phone numbers and unrecognized label strings. Exact-hash overlap is not a substitute for near-duplicate or campaign leakage analysis. Dataset licensing statements do not by themselves resolve third-party rights, privacy or participant-consent questions for source message content. Human source/legal/privacy review remains outstanding.

