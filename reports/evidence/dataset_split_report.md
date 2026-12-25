# Phase 2C Historical Dataset Split Report

## Corrected split

- Dataset: cleaned UCI SMS Spam Collection.
- Seed: 42; target proportions 70%/15%/15%.
- Exact and near relationships are united into connected components before splitting.
- All partitions contain both classes; no connected component crosses partitions.
- No TF-IDF fitting, model training or threshold tuning occurred.

| Partition | Records | Ham | Spam | Proportion |
|---|---:|---:|---:|---:|
| Train | 3,577 | 3,152 | 425 | 69.99% |
| Validation | 766 | 674 | 92 | 14.99% |
| Test | 767 | 675 | 92 | 15.01% |

## Checksum investigation

The test checksum hashes the complete UTF-8 CSV bytes at `data/processed/uci_sms_spam_test.csv`, including the header, redacted text, labels, identifiers, group IDs and static URL feature columns. The current actual SHA-256 is:

`10dd4462990e51d128311c06dc77f8c1ebf22105038e0b266c1f5614c7913c84`

The prior Phase 2B test CSV was recovered from the local DVC content-addressed cache (cache MD5 `4392e01f988e7bbaf0206c6bc5d51818`) and verified directly:

- Prior actual SHA-256: `e67d2d95aac9a703519e3eca94eef4a140815af7f05d831d354d7f5b1efe123c`
- Prior distribution: 767 records; 681 ham, 86 spam.
- Corrected distribution: 767 records; 675 ham, 92 spam.

The earlier Phase 2C evidence incorrectly repeated the corrected checksum as the previous checksum; it was not an actual hash of the prior file. The prior CSV had five columns, while the corrected CSV has twelve, including structural URL features. Additionally, only 127 record IDs are shared between the two test sets (640 prior-only and 640 corrected-only). The split changed when connected-component grouping and group-aware assignment were corrected before any model training. The corrected checksum, prior checksum, prior distribution and dataset version are recorded in `data/manifests/uci_sms_split_manifest.json`. DVC lock metadata is checked against current pipeline outputs.
