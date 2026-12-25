# Phase 2C Data Cleaning Report

Raw datasets were preserved. Processed message text uses `<URL>`, `<EMAIL>` and `<PHONE>` placeholders. The reported English restriction uses the source `language` field and is not an independent language-identification result.

## Sequential IMC25 English accounting

| Sequential step | Records removed | Remaining |
|---|---:|---:|
| Initial English source records | — | 22,078 |
| Empty text or category records | 1 | 22,077 |
| Conflicting source-category groups (241 groups) | 2,163 | 19,914 |
| Exact duplicate records within eligible components | 5,969 | 13,945 |
| Near-duplicate records after exact collapse | 2,782 | 11,163 |
| Historical cross-dataset overlap exclusions | 0 | 11,163 |
| Other eligibility exclusions | 0 | 11,163 |
| **Final English cohort** | **10,915 total** | **11,163** |

The one empty category record is removed before conflict analysis. Conflict quarantine counts all records in mixed-category connected components, not just the 242 groups. The 2,163 conflict records are separate from the 5,969 exact and 2,782 near-duplicate removals.

## Sequential English banking subset accounting

| Sequential step | Records removed | Remaining |
|---|---:|---:|
| Initial English records with source `scam_type=banking` | — | 10,495 |
| Empty text/category records | 0 | 10,495 |
| Records in mixed-category duplicate components quarantined | 921 | 9,574 |
| Exact duplicate records | 3,839 | 5,735 |
| Near-duplicate records after exact collapse | 1,819 | 3,916 |
| Historical cross-dataset overlap exclusions | 0 | 3,916 |
| Other eligibility exclusions | 0 | 3,916 |
| **Final English banking subset** | **6,579 total** | **3,916** |

The 3,916 banking records are all present in the final 11,163-record English cohort. `scam_type=banking` remains a source category, not independently verified financial fraud.

## UCI historical cohort

- Original: 5,574.
- Exact duplicate records removed: 464.
- Conflicting exact-label groups quarantined: 0.
- Cleaned eligible: 5,110 (4,501 ham; 609 spam).
- Unified exact/near connected components: 80.

## Processing decisions and limits

- NFKC Unicode and whitespace normalization are deterministic.
- Exact and near relationships are merged with union-find into one connected component.
- Near candidates use prefix20, suffix20, length buckets and three rare character-4-grams; RapidFuzz ratio threshold is 92.
- Exact duplicates are removed before near-duplicate representatives, following conflict-group quarantine.
- URLs are not visited or resolved. Redacted message text is the future TF-IDF input; structural URL features are separate.
- No campaign IDs are verified. Semantic or campaign-level leakage cannot be ruled out.
- Human source-rights, privacy and academic reviews remain outstanding.
