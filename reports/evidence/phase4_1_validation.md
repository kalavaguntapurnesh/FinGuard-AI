# Phase 4.1 Validation Evidence

The original Phase 4 outputs remain preserved as `reports/phase4/phase4_baseline_original.json` and `reports/phase4/tables/phase4_baseline_original_by_scenario.csv`.

The original development findings reported 21/60 exact risk-category agreement after the Phase 4 baseline methodology; rules-only remained at 23/60 and hybrid without URL at 23/60. Complete hybrid remained at 21/60.

The refined configuration does not claim that the hybrid exceeds rules-only. It preserves the 25/55 heuristic thresholds, removes low-value legitimate-context contributions and adds bounded insufficient-evidence handling.

No original held-out scenario message or expected outcome was inspected or evaluated.

### Terminology correction recorded in Phase 5

For the original development confusion matrix, total high-risk under-escalations are 32: 19 were assigned medium risk and 13 were assigned low observed risk. The preserved error-analysis JSON field `under_escalation_expected_high: 13` corresponds to the high-to-low subset, not the total. Original metrics and authored expectations were not changed.
