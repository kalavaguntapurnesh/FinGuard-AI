# Phase 2C Leakage Prevention Report

## Duplicate and overlap method

Text is normalized with NFKC, case-folding and whitespace collapse; URL, email and phone material is reduced to structural placeholders for duplicate analysis. Exact duplicates use a hash of this normalized form. Near-duplicate candidate pairs use prefix20, suffix20, length buckets and three rare character-4-grams, with a RapidFuzz ratio threshold of 92. Union-find merges exact and near links into connected components.

This is a practical candidate strategy, not complete campaign or semantic leakage prevention. No verified campaign identifiers are available.

## Historical split isolation

The corrected UCI dataset assigns each connected component to exactly one partition. The frozen test contains 767 records (675 ham, 92 spam). Direct checks verify record IDs, labels, group IDs and assignments against the manifest.

## Contemporary overlap and cohort removals

The overlap check is computed between the eligible historical corpus and deduplicated English IMC25 cohort under the same exact and near candidate policies.

| Check | Actual count |
|---|---:|
| Exact UCI–IMC25 overlap | 0 |
| Near UCI–IMC25 overlap | 0 |
| Contemporary records excluded for overlap | 0 |
| IMC25 mixed-category components quarantined | 2,163 records in 241 groups |
| IMC25 empty-category record removed before conflict analysis | 1 |

English IMC25 accounting is: 22,078 initial; 1 invalid/empty; 2,163 category-conflict quarantine; 5,969 exact duplicate records; 2,782 near-duplicate records; 0 overlap; 0 other exclusions; 11,163 final.

## Synthetic set isolation

The 100 authored fictional scenarios are partitioned by disjoint template families (60 development, 40 held-out). Cross-partition exact overlap is 0 and near overlap is 0. These are authored expectations, not observed ground truth.

## Residual limitations

Exact/near checks cannot establish campaign independence or detect every paraphrase. Contemporary labels are source-defined, and the banking category is not financial-fraud ground truth. Data rights, privacy and academic review remain unresolved.
