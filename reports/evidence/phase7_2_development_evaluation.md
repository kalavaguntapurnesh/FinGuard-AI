# Phase 7.2 Development Evaluation and Ablation

## Scope

The evaluation loaded only the 60 original development scenarios and the 20 supplementary development scenarios. The 40 reserved scenarios were not read or evaluated.

## Main result

| Metric | Original | Refined |
|---|---:|---:|
| Exact agreement | 21/60 | 54/60 |
| High-risk under-escalation | 32/49 | 0/49 |
| Supplementary agreement | 18/20 | 20/20 |
| Hybrid excluding URL agreement | 23/60 | 52/60 |
| Rules-only agreement | 23/60 | 53/60 |
| ML-only mapping agreement | 3/60 | 3/60 |

## Four-level confusion matrices

Underlying matrices and scenario-level evidence are in `reports/phase7_2/`.

The original high-risk row was:

- 17 high observed;
- 19 medium observed;
- 13 low observed.

The refined high-risk row was 49 high observed.

## Supplementary protection

The refined configuration preserved:

- 16 authored low-risk supplementary cases;
- 4 authored insufficient/ambiguous cases.

## Latency

The latest evaluation records median and P95 in-process latency in `reports/phase7_2/tables/phase7_2_latency_comparison.csv`.

These are warm serial Python measurements, not API, database, network or concurrent-load benchmarks.

## Limits

These are authored synthetic development results. They do not establish real-world financial-fraud accuracy, precision, recall or false-positive/sensitivity performance.
