# Data Strategy

## Dataset A — UCI SMS Spam Collection

- Purpose: reproduce the original Part 1 baseline.
- Source: [UCI dataset 228](https://archive.ics.uci.edu/dataset/228/sms+spam+collection), accessed 24 December 2026.
- Licence: UCI states CC BY 4.0.
- Inspected local file: 5,574 rows; 4,827 ham and 747 spam; 2 fields; no missing values reported by the line-oriented parser. Exact text duplicates: 415 rows.
- Status: locally acquired and hash-recorded; mandatory historical baseline source.
- Constraint: spam labels do not represent financial-fraud ground truth.

## Dataset B — SMS Phishing Dataset

- Publication: "On SMS Phishing Tactics and Infrastructure", 2024.
- Repository: https://github.com/wspr-ncsu/sms-phishing
- Purpose: contemporary phishing patterns and campaign evidence.
- Repository metadata was checked at commit `a4f18cedc9909cbf8234eea3c2028080a1e95cd4`. Its README describes raw messages and destination-number data; the repository MIT text does not clearly establish that its scope covers these records.
- Status: **not downloaded**. Defer until underlying data rights, privacy and ethics implications are resolved. Publication-level counts must not be treated as counts of a locally inspected release.

## Dataset C — Smishing Dataset IMC25

- Repository: https://github.com/reportsmishing/Smishing-Dataset-IMC25
- DOI: https://doi.org/10.1145/3730567.3764431
- Purpose: independent contemporary smishing evaluation.
- Repository README and `LICENSE.txt` state CC BY 4.0. Repository revision inspected: `a6175560b57387199871e51fbef6bc523d2516b4`.
- Inspected `final_dataset_output.csv`: 33,869 rows, 12 columns, 145,117 empty cells across the file, and 9,111 repeated normalized text rows (24,758 distinct normalized text hashes). Its `scam_type` metadata includes 15,277 `banking` entries and 81 empty entries; this is not a verified binary financial-fraud/not-fraud target.
- The artifact is labelled as smishing in its README; no legitimate/negative cohort was identified in the released table. The separate `time_day.csv` contains 9,432 weekday/time rows, not dated SMS records.
- Exact normalized message-hash overlap with UCI: 0. No near-duplicate or campaign-level cross-source analysis has been done.
- Status: locally acquired and hash-recorded for initial inspection. Keep raw records local and ignored by Git; do not redistribute before rights/privacy review.

## Dataset D — FinGuard-500

- Proposed curated dataset; no records have been created or collected.
- Target: 250 legitimate banking messages, 75 impersonation scams, 50 fraudulent payment requests, 50 credential-theft attempts, 50 fake transaction alerts and 25 other financial-phishing messages.
- Targets are not existing distributions.
- If sufficient verified legitimate messages are unavailable, the target will be reduced and disclosed.

## Dataset E — Synthetic robustness scenarios

Separate synthetic records will support validation, obfuscation, boundary conditions and failure handling. Synthetic results will never be presented as real-world generalisation.

## Unified data rules

- Use mutually exclusive primary categories and optional secondary indicators.
- Prevent exact, near-duplicate and campaign overlap across splits.
- Perform source, licence and provenance verification before use.
- Fit preprocessing only on training data.
- Freeze test datasets and report random seeds.
- Preserve uncertain/unknown labels rather than inventing classifications.
- Avoid redistributing restricted datasets.
- Keep source fields and source-defined labels distinct from inferred FinGuard outcomes. In particular, UCI ham is not verified legitimate banking traffic, and a smishing `scam_type` value is not a negative/control label.

## Phase 2B processing decisions

- UCI records are parsed from the original tab-separated source; invalid labels and empty text are excluded.
- Unicode is NFKC-normalized and text is whitespace-normalized. Privacy redaction uses `<URL>`, `<EMAIL>` and `<PHONE>` placeholders while raw model text remains local.
- Exact duplicate text is removed, consistent exact groups retain one representative, and conflicting exact groups are quarantined.
- Near-duplicate grouping uses privacy-safe normalized text, prefix/suffix and length blocks plus three rare character-4-grams, with RapidFuzz ratio threshold 92.
- UCI eligibility uses only source labels `ham` and `spam`; ham remains non-spam, not legitimate banking.
- IMC25 retains source `language` and `scam_type` metadata. English means the source label `English`, and is not independently verified language identification.
- English and English-banking IMC25 cohorts are external positive-smishing cohorts for later eligibility decisions; they are not financial-fraud ground truth.

## Phase 2C corrections

- Exact and near relationships are merged with union-find, producing one final duplicate-group identifier per connected component.
- Near-candidate generation uses prefix20, suffix20, length buckets and rare character-4-grams with RapidFuzz threshold 92.
- English IMC25 cohorts are deduplicated and conflicting source categories are quarantined.
- Cross-dataset exact and near overlap is recomputed before external-cohort export.
- Synthetic scenarios are 100 realistic fictional SMS cases with 60/40 development/test template-family partitions.
- Structural URL features are retained separately; redacted text remains the only TF-IDF input and no URL is resolved.

## Feasibility checkpoint

## Phase 2A feasibility result

The current acquisitions support the planned historical spam baseline and a positive-class contemporary smishing check only after formal label-compatibility review. They do **not** provide a compatible legitimate-banking comparison group for binary financial-fraud risk evaluation. Dataset B remains deferred; FinGuard-500 has not been created. Therefore, Track C cannot currently support a measured financial-fraud classifier/rule/hybrid comparison. If no approved compatible labels are obtained, narrow claims to validated SMS classification and transparent financial-risk indicator testing.

