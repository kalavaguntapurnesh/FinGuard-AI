# Phase 4 Development Evaluation

Only 60 development scenarios were used. The 40 held-out scenarios were not read or evaluated. Synthetic expectations are authored scenario expectations, not real-world fraud ground truth.

The final development run reported:

- exact risk-category agreement: 21/60;
- complete-hybrid outputs: 17 high, 23 medium and 20 low;
- abstentions: 0;
- mapped indicator coverage: 90/113 (0.796);
- protective-action coverage: 78/103 (0.758);
- no benign false-escalation measure because the development cohort contains no low-risk cases.

Development ablation mappings:

| Component | Development agreement |
|---|---:|
| ML-only mapping | 3/60 |
| Rules-only | 23/60 |
| Hybrid without URL | 23/60 |
| Complete hybrid | 21/60 |

These mappings are descriptive synthetic checks, not empirical fraud accuracy. No claim of hybrid improvement is made.
