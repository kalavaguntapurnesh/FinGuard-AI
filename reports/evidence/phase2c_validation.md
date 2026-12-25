# Phase 2C Final Data Quality and Leakage Validation

Validation date: 24 December 2026.

## Duplicate correction

Exact and near relationships are combined with union-find connected components. A record is assigned one final `duplicate_group_id`; no exact/near identifiers are concatenated. Prefix, suffix and character-4-gram blocking generate near-duplicate candidates with RapidFuzz ratio threshold 92.

## Corrected counts

| Item | Actual result |
|---|---:|
| UCI original | 5,574 |
| UCI exact duplicate records removed | 464 |
| UCI conflicting exact groups quarantined | 0 |
| UCI cleaned eligible | 5,110 |
| UCI duplicate components | 80 |
| UCI train / validation / test | 3,577 / 766 / 767 |

Historical class distributions:

- Train: ham 3,152; spam 425.
- Validation: ham 674; spam 92.
- Test: ham 675; spam 92.

## IMC25 cohorts

English source records: 22,078. Sequential removals are 1 invalid/empty, 2,163 records in 241 category-conflict groups, 5,969 exact duplicate records and 2,782 near-duplicate records; overlap and other exclusions are both 0. Final: 11,163.

English banking starts with 10,495 records. Sequential removals are 0 invalid/empty, 921 mixed-category records, 3,839 exact duplicates, 1,819 near duplicates, 0 overlap and 0 other exclusions. Final: 3,916. Direct group-ID membership verification confirms all 3,916 are in the final English cohort.

The banking cohort is derived as a subset of the final English cohort. It remains source-category data, not independently verified financial-fraud ground truth.

## Leakage

Exact UCI-to-IMC25 overlap: 0 records. Near-duplicate overlap: 0 records. The overlap is recomputed by code rather than hardcoded.

## Synthetic scenarios

There are 100 realistic fictional scenarios: 60 development and 40 held-out test records. Template families are disjoint across partitions. Exact and near cross-partition overlap counts are recorded in `phase2c_processing_summary.json`.
Actual exact synthetic overlap: 0. Actual near synthetic overlap: 0.

## Static URL features

Privacy-safe structural features include URL count, total URL length, HTTPS count, IP-host, punycode, subdomain count and unusual-host indicator. Raw URLs are not stored in reports. No URL request or resolution occurs.

## Frozen test checksum

The current test CSV SHA-256 is `10dd4462990e51d128311c06dc77f8c1ebf22105038e0b266c1f5614c7913c84`; direct counts are 767 rows (675 ham, 92 spam). The Phase 2B test CSV was recovered from the local DVC cache and verified at SHA-256 `e67d2d95aac9a703519e3eca94eef4a140815af7f05d831d354d7f5b1efe123c` (cache MD5 `4392e01f988e7bbaf0206c6bc5d51818`), with 767 rows (681 ham, 86 spam). The prior Phase 2C report had incorrectly repeated the current checksum. Only 127 test record IDs are shared; the corrected assignment changed before training due to unified duplicate-connected component grouping. The CSV schema also grew from five to twelve fields. See `dataset_split_report.md`.

## Automated validation

The complete applicable suite passed **21 tests with 0 failures** using pytest 8.3.4. `pip check` reported no broken requirements.

## DVC verification

The portable `python` commands in `dvc.yaml` ran successfully with `dvc repro`. Final `dvc status` reported "Data and pipelines are up to date." No external storage was configured.

## Phase boundary

No model was trained, TF-IDF was fitted, threshold was tuned, risk engine implemented, backend/frontend implemented or additional dataset downloaded.
