# Phase 9 Held-Out Synthetic Evaluation

Exactly 40 held-out records in eight template families were evaluated after the protocol freeze.

| Approach | Matched | Denominator | Agreement |
|---|---:|---:|---:|
| E2 ML-only | 20 | 40 | 50.0% |
| E3 rules-only | 21 | 40 | 52.5% |
| E4 hybrid no URL | 19 | 40 | 47.5% |
| E5 original hybrid | 19 | 40 | 47.5% |
| E6 refined hybrid | 19 | 40 | 47.5% |

The original and refined hybrid both regressed below rules-only on this held-out distribution. The refined hybrid did not outperform rules-only or demonstrate a superior held-out result.

High-risk under-escalation:

- E2: 7/7
- E3: 3/7
- E4: 3/7
- E5: 7/7
- E6: 3/7

E6 produced 2 high-to-low and 1 high-to-insufficient; it had no high-to-medium outcome.

E6 abstained 9/40; non-abstained coverage was 31/40.
