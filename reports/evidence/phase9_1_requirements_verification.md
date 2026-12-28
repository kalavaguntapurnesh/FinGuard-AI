# Phase 9.1 Original Requirements Verification

## Source

The original requirements and acceptance criteria are transcribed from the submitted Part 1 evidence in `reports/evidence/phase7_1_financial_dataset_feasibility_report.md`, which identifies the exact ten IDs and criteria from Group 4.

## Full matrix

See `reports/tables/part1_requirements_traceability.csv`.

## Actual decisions

### PASS

- FR-02
- MR-01
- MR-02
- NFR-01

### PARTIALLY_VERIFIED

- FR-01
- FR-03
- NFR-02
- NFR-03
- NFR-04
- NFR-05

### FAIL

None.

### NOT_VERIFIED

None.

## FR-01

The live API accepted a valid fictional message and the API suite accepted valid/invalid payload classes. The original submitted predefined valid corpus was not recovered, so exact original-input equivalence is partial.

## FR-02

Every applicable frozen test record received a spam/ham classification. The 767-record confusion matrix shows 674 TN, 1 FP, 8 FN and 84 TP.

## FR-03

The actual model explanation is returned with coefficient reconstruction. Exact denominators over every original valid corpus were not available, so FR-03 is partial.

## MR-01

Spam F1:

\[
TP/(TP + 0.5(FP+FN)) = 84/(84+0.5(1+8)) = 0.9491525424
\]

The target 0.93 is exceeded.

## MR-02

Spam recall:

\[
TP/(TP+FN)=84/(84+8)=0.9130434783
\]

The target 0.90 is exceeded.

## NFR-01

False-positive rate:

\[
FP/(FP+TN)=1/(1+674)=0.0014814815
\]

This is below 0.02.

## NFR-02

The local Windows HTTP P95 was 291.854945 ms for 200 requests at 10 clients. The target is specifically stated for a Colab CPU environment, so this requirement is partial.

## NFR-03

Tests cover blank/whitespace messages, wrong types, overlength input, extra fields, malformed JSON, unsupported media, oversized bodies, unavailable runtime, timeout and concurrency. This is partial because the original predefined invalid corpus is unavailable.

## NFR-04

The split and model evidence contain seed 42, fixed partitions, pinned dependencies and configuration. DVC has a warning involving prior Phase 4 dependencies/outputs. This prevents a full clean-pipeline reproducibility claim, so NFR-04 is partial.

## NFR-05

Raw SMS and URL persistence are excluded, administrator routes are protected and feedback is consented. Independent formal assurance remains outside verified evidence, so NFR-05 is partial.

## Final test and DVC evidence

- Relevant backend/database/admin suite: 50 passed.
- Frontend suite: 15 passed.
- `pip check`: no broken requirements.
- `git diff --check`: passed.
- DVC status: prior Phase 4/4.1 dependencies and outputs are stale/changed; no reproduction or lock overwrite was performed.
