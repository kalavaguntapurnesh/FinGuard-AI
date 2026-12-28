# Phase 7.1 Financial Dataset Feasibility Report

**Decision: NO-GO**

The initial conditional decision for controlled acquisition and descriptive investigation could not proceed because the official Mendeley/S3 delivery endpoints blocked both direct and browser-assisted retrieval. This is a **NO-GO** for acquisition, inspection, evaluation and integration in the current environment. It does **not** authorise training, retraining, threshold selection or change, held-out evaluation, pipeline integration, or claims that the dataset establishes financial-fraud ground truth.

## Purpose and scope

Phase 7.1 investigates the contemporary **Financial scams detection dataset** published on Mendeley Data for feasibility alongside the existing SMS-spam baseline. It does not replace or alter the original SMS classification pipeline.

This report is an evidence-gated feasibility result. No Mendeley payload was successfully downloaded or opened. No external-data row was added to training, validation, test, or held-out partitions. The 40 held-out financial scenarios remain untouched.

## Phase 7.1 acquisition investigation

### Official acquisition result

The official Mendeley page for DOI `10.17632/znsk27yk3h.2` was reachable and showed:

- one deposited CSV file;
- displayed file size: 46.3 KB;
- archive download link: `/public-api/zip/znsk27yk3h/download/2`;
- displayed archive size: 13 KB;
- CC BY 4.0 licence;
- Version 2, published 22 October 2025.

The acquisition attempts failed at the official delivery layer:

1. The aggregate ZIP endpoint returned a connection reset after a partial 1,772-byte transfer. No ZIP file was retained.
2. The official single-file HTTP endpoint returned HTTP 403. No CSV file was retained.
3. Browser-assisted ZIP download redirected to a signed AWS S3 URL and failed with `net::ERR_ABORTED`.
4. Browser-assisted single-file download redirected to a public-files AWS S3 URL and failed with `net::ERR_ABORTED`.

No unofficial mirror or unreviewed third-party copy was used.

### Requested investigation findings

| Requested item | Verified finding | Status |
|---|---|---|
| Actual number of records | Not available: the payload was not retrieved. | UNKNOWN |
| Available columns | Not available: the schema was not retrieved. | UNKNOWN |
| Scam and ham counts | Not available: row labels were not retrieved. | UNKNOWN |
| English and Bangla counts | Not verifiable from publisher metadata alone. | UNKNOWN |
| Communication-channel metadata | Not verifiable from the publisher page or downloaded file. The description mentions SMS, chat and email collection in aggregate, but no field-level channel column was established. | UNVERIFIED |
| Financial message relevance | Publisher metadata states fake banking/payment, lottery, loan, job, OTP and account-related scam categories, but row-level relevance was not inspected. | PARTIAL METADATA ONLY |
| Duplicate records and cross-dataset overlap | Not available: no payload or normalized text records were inspected. | UNKNOWN |
| Privacy and label limitations | Publisher metadata claims consent, removal/anonymisation and manual `scam`/`ham` labelling. Participant-level consent evidence, anonymisation procedure, label definitions, annotation agreement and re-identification review are absent. | UNVERIFIED |
| Eligibility for independent evaluation | Not eligible in this phase because the payload and row-level labels could not be verified, and no comparable fraud ground truth was established. | NO-GO |

No record count, column name, label count, language count, duplicate count or overlap count is reported above. These values are intentionally unknown rather than fabricated.

### Acquisition blocker and stop condition

The precise blocker was a failure of the official Mendeley/S3 file-delivery mechanism in this environment:

- direct aggregate ZIP: connection reset;
- direct CSV: HTTP 403;
- browser aggregate and CSV downloads: signed/public S3 request aborted.

The page itself and DataCite metadata were readable. This does not establish that the dataset is unsuitable; it establishes that the data could not be acquired and inspected under the current controls. Phase 7.1 stops here. No Phase 7.2 work is started.

## Decision summary

| Area | Result | Rationale |
|---|---|---|
| Original pipeline integrity | PASS | The model, risk configuration, and frozen historical test checksum remain unchanged. |
| Data provenance | PARTIAL | Publisher, creators, institution, DOI, publication date, collection methods and intended purpose are identified, but participant-level consent evidence and collection audit material are not present in the workspace. |
| Licence and reuse | PARTIAL | DataCite/Mendeley metadata identifies CC BY 4.0, but attribution and redistribution terms still require verification against the deposited files and their dataset-specific documentation. |
| Labels | PARTIAL | Publisher description states manual `scam`/`ham` labels, but no deposited-file label audit, inter-annotator method, class-definition document or row-level evidence is locally available. |
| Privacy | PARTIAL | Publisher description claims removal/anonymisation of names, phone numbers, account numbers and email addresses. This claim is not independently verified. |
| Leakage | UNASSESSED | Actual file schema and text records have not been inspected, so exact/near overlap, duplicate components and campaign/source grouping cannot be established. |
| Existing pipeline use | NO-GO | No retraining or threshold change is permitted, and no held-out evaluation or model-selection use is authorised. |
| Acquisition/inspection | NO-GO | Official Mendeley/S3 delivery failed through connection reset, HTTP 403 and browser `ERR_ABORTED` responses. |

## Primary source provenance

- Title: **Financial scams detection dataset**
- Version: 2
- Publisher: Mendeley Data
- DOI: `10.17632/znsk27yk3h.2`
- Published: 22 October 2025
- Parent DOI: `10.17632/znsk27yk3h`
- Creators: Al Rafi Ahmed and Gazi Faizul Islam
- Institutional contributor: International University of Business Agriculture and Technology
- Stated licence: Creative Commons Attribution 4.0 International (`CC BY 4.0`)

The source page states that records were collected through Google Forms, handwritten submissions and direct observation of SMS, chat and email content, and that contributors gave consent. It states that each message was manually labelled `scam` or `ham`.

These statements are publisher metadata, not independent proof of consent, annotation quality, representativeness or data rights. Version 2 and the DOI should be retained as the acquisition identity.

## Dataset claims requiring verification

The following claims cannot be accepted until the deposited files and supporting documentation are reviewed:

1. Actual file names, formats, row counts and schema.
2. Whether `scam` and `ham` are binary ground-truth labels or coarse awareness categories.
3. Whether `ham` means benign, legitimate, or merely non-scam.
4. Whether positive and negative records come from comparable collection channels and populations.
5. Whether duplicate messages, template families or participant/collection-source identifiers cause leakage.
6. Whether English and Bangla texts are consistently labelled and encoded.
7. Whether any names, phone numbers, account identifiers, email addresses or other identifiers remain.
8. Whether consent scope authorises this academic/engineering use and redistribution.
9. Whether the deposited archive contains only the original data or derived copies and redundant files.
10. Whether each file is covered by the stated CC BY 4.0 licence.

## Label compatibility

The source's `scam`/`ham` labels are not assumed to be equivalent to:

- verified financial-fraud outcomes;
- legitimate-bank/customer-communication outcomes;
- spam versus ham labels;
- a positive/negative banking-risk target;
- real-world confirmed loss or fraud.

Until label definitions and outcome comparability are documented and independently reviewed, no accuracy, precision, recall, false-positive rate or fraud-detection performance should be computed from this dataset.

## Privacy and leakage safeguards

The dataset must remain outside the SMS training, validation and frozen-test directories and must not enter the 40 held-out-scenario workflow.

Recommended controlled acquisition location:

- `data/external/mendeley_financial_scams_v2/`
- raw payload files and DVC cache remain ignored from source control unless a formal redistribution decision is documented;
- store provenance, licence, size, SHA-256 and inspection metadata in a separate manifest.

Before any local analysis, the following checks are required:

- schema and data-type inventory;
- bounded counts and label distributions only;
- missing, duplicate and near-duplicate message analysis;
- source/channel/participant availability and grouping;
- exact and near-overlap checks against UCI and IMC25 where eligible;
- static privacy scan for names/phone/account/email patterns without publishing values;
- re-identification, consent-scope and data-minimisation review;
- source licence/documentation review;
- human/academic approval if held by the institution.

Only aggregate, de-identified inspection results may be published.

## Original Part 1 requirement preservation

The exact ten requirements extracted from Group 4's submitted Part 1 report are shown below. Phase 7.1 does not alter or reinterpret any of them.

| ID | Requirement | Acceptance criterion |
|---|---|---|
| FR-01 | Accept valid, non-empty English SMS text. | 100% of predefined valid inputs accepted. |
| FR-02 | Classify each valid SMS as spam or ham. | Every valid test input receives one label. |
| FR-03 | Provide feature-level decision evidence. | Explanation produced for at least 95% of valid predictions. |
| MR-01 | Maintain strong minority-class performance. | Spam F1 >= 0.93. |
| MR-02 | Detect most spam messages. | Spam recall >= 0.90. |
| NFR-01 | Limit legitimate-message blocking. | False-positive rate <= 2%. |
| NFR-02 | Support interactive use. | P95 latency <= 1 second on the stated Colab CPU. |
| NFR-03 | Handle invalid input safely. | All predefined invalid cases handled without crash. |
| NFR-04 | Support reproducible evaluation. | Seed, split, preprocessing, hyperparameters and package versions recorded. |
| NFR-05 | Protect SMS message privacy. | Routine logs contain no SMS text; retained investigation data requires authorised, restricted access. |

## Locked integrity verification

The following SHA-256 values were checked before this review and must remain unchanged unless a separately approved and documented repository change occurs:

| Artifact | SHA-256 |
|---|---|
| Locked selected pipeline | `c4ecdb4a09a260c74819baea567d145118a639e3756c3b0de151c1f7c46fce6d` |
| Frozen risk configuration | `c1ce7bad69113ff982c4d095d97e4af9ccb72f4a276f53324fcd419479ba2a20` |
| Frozen UCI test dataset | `10dd4462990e51d128311c06dc77f8c1ebf22105038e0b266c1f5614c7913c84` |

No model retraining, threshold fitting or threshold change occurred. No DVC reproduction, historical test rerun or held-out-scenario evaluation occurred during this phase.

## Retry prerequisites; no Phase 7.2 started

A future acquisition attempt would require all of the following, but no Phase 7.2 task is started by this report:

1. The exact deposited files and version 2 licence/documentation are verified.
2. Participant consent scope and privacy treatment are reviewed.
3. Label definitions and annotation process are documented.
4. A separate external-data directory and manifest are created.
5. Raw text and identifiers remain excluded from Git and reports.
6. Exact/near duplicate and source overlap checks are completed.
7. A human or domain reviewer confirms that `scam` and `ham` are not misrepresented as banking ground truth.

All later data use must remain observational and separate from the frozen evaluation data unless a later phase explicitly supersedes this gate and receives the required approvals.

## Final decision

**NO-GO** for acquisition and row-level inspection in the current environment because the official payload could not be retrieved.

**NO-GO** for model retraining, threshold changes, held-out evaluation, financial-fraud performance claims, or integration of the new data into the original pipeline until a verified payload and all Phase 7.1 safeguards are evidenced.
