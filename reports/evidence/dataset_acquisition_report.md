# Phase 2A Dataset Acquisition Report

Acquisition date: 24 December 2026. This report records local downloads only; it does not indicate that the data are eligible for every planned experiment.

## Environment and tooling

- Host: Windows 10 AMD64; terminal Python 3.10.11.
- Project environment: `.venv`.
- Direct dependencies pinned in `requirements-data.txt`: NumPy 2.1.3, pandas 2.2.3, requests 2.32.3, pytest 8.3.4, DVC 3.59.0, pathspec 0.12.1.
- DVC initialization initially failed with pathspec 1.1.1; pinning the compatible 0.12.1 release resolved initialization.
- Acquisition and inspection scripts: `scripts/download_datasets.py`, `scripts/inspect_datasets.py`.
- The downloader accepts fixed, reviewed URLs only; allows HTTPS on `archive.ics.uci.edu` and `raw.githubusercontent.com`; validates each redirect before following it; applies timeouts and byte caps; and rejects unsafe or unreviewed archive members. It never reads or fetches URLs found in records.
- Inspection emits schemas, counts, hashes, bounded source-label categories, duplicate counts and static URL-pattern counts only. Raw message text, destination numbers and URL values are not written to reports.

## Acquired assets

| Dataset/asset | Local records/size | SHA-256 | Source/licence status |
|---|---:|---|---|
| UCI source archive | 203,415 bytes | `1587ea43e58e82b14ff1f5425c88e17f8496bfcdb67a583dbff9eefaf9963ce3` | UCI official download; UCI page states CC BY 4.0 |
| UCI `SMSSpamCollection` | 5,574 rows; 477,907 bytes | `7d039a24a6083ed9ef0f806ebad56bbb976e3aeb8de05669173bfdc4996c239d` | Extracted after ZIP path/member/size checks |
| UCI `readme` | 5,868 bytes | `8753cd2d3cab68f80c8257851b8c2037778c267f55accb6fd1b5a2e32d36a84e` | Extracted after archive validation |
| IMC25 `final_dataset_output.csv` | 33,869 rows; 9,462,365 bytes | `1bbd1e9e82c3ea023112207b80da268a5c4a07d2353c2b0898360ab037fa9a64` | Pinned repository commit; README and `LICENSE.txt` state CC BY 4.0 |
| IMC25 `time_day.csv` | 9,432 rows; 171,441 bytes | `a0f9afb70836990109e9ea687384e93b2a60fd7813e13f424ea7a9d062440b11` | Pinned repository commit; weekday/time-of-day data |
| IMC25 `README.md` | 2,147 bytes | `b79688d40f59b52896495a3bcb45f6f0220256388355548db1ccb6f7cd47b254` | Source artifact documentation |
| IMC25 `LICENSE.txt` | 18,650 bytes | `7e7170e3cebf88a9f60c7b8421418323c09304da1af4d5e90f4da1dc1c8a2661` | CC BY 4.0 text |

The per-download timestamps, URLs, paths, byte counts and hashes are preserved in `reports/evidence/dataset_acquisition_report.json`. Static source/licence decisions are in `data/manifests/dataset_sources.json`.

## Deferred source

The 2024 SMS Phishing Dataset at commit `a4f18cedc9909cbf8234eea3c2028080a1e95cd4` was **not downloaded**. Its README describes raw messages and destination-number data, while the repository MIT text does not clearly establish that its licence applies to these underlying records. Data-rights, privacy and ethics review or permission is required before acquisition.

## DVC and Git handling

- DVC 3.59.0 was initialized locally and generated sidecars for the two CC BY 4.0 dataset folders. DVC configuration and pointer metadata are staged; no raw payload file is staged or force-added to Git.
- No DVC remote is configured; no `dvc push` or external data upload occurred. DVC analytics were disabled locally after initialization.
- Git ignore checks confirm that raw UCI and IMC25 payloads remain ignored while the DVC sidecars remain trackable.
- The repository has no commit. DVC's `status` command reported that no data/pipelines are tracked in the project yet, even though sidecars and local cache entries were created. Recheck DVC status after an approved initial Git commit; no commit was made as part of this phase.

## Final local verification

The following checks were run after acquisition and inspection:

| Check | Actual outcome |
|---|---|
| Recomputed SHA-256 for acquired and safely extracted assets | PASS — all 7 files match the hashes in `dataset_acquisition_report.json`. |
| Dataset inventory and overlap summaries | PASS — UCI 5,574 rows; IMC25 primary CSV 33,869 rows; `time_day.csv` 9,432 rows; exact normalized-message hash overlap 0. |
| Summary privacy scan | PASS — `initial_dataset_statistics.csv` contains no URL-like strings, phone-like numbers or the tested phone-number sentinel. |
| Git ignore behavior | PASS — raw payload examples and `.env` are ignored; DVC pointers, the dataset manifest, `.env.example` and `data/raw/.gitkeep` are not ignored. `git ls-files -- data/raw` contains only DVC sidecars, not payloads. |
| Scope and remote checks | PASS — no non-placeholder files under application directories, no model files, no synthetic records, no root actual `.env`, no deferred Dataset B directory, and no Git or DVC remote. |
| Git and DVC state | PASS — no commits or configured Git remotes; DVC reports that no data or pipelines are tracked yet. Git status shows the local project as uncommitted; only DVC configuration and pointer sidecars are staged. |

These are local workspace checks only. They do not constitute legal/privacy approval, validate message contents, or make the current sources eligible for financial-fraud classification.

