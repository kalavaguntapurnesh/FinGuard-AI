# Hybrid Risk Methodology

Phase 4 combines three independently identifiable evidence sources:

1. the locked Phase 3 character-TF-IDF Logistic Regression SMS spam score;
2. bounded financial-indicator text matches; and
3. offline structural URL characteristics.

The spam score is uncalibrated, is not a fraud probability, and is not a replacement for fraud labels. The risk index is a capped heuristic sum of deduplicated text-indicator groups, URL indicator groups and limited spam support. Its configuration and thresholds are in `configs/phase4_risk.yaml`; the indicator catalogue is in `configs/financial_indicators.yaml`.

Risk categories are `LOW_OBSERVED_RISK`, `MEDIUM_RISK`, `HIGH_RISK` and `INSUFFICIENT_EVIDENCE`. The provisional thresholds are 25 for medium and 55 for high. SMS spam support contributes 10 points only when financial text evidence reaches 20 points. URL and text points are capped at 100. Deduplication uses the maximum configured points within a rule group, preventing repeated correlated matches from accumulating repeatedly.

This is decision-support policy only. It has no validated real-world fraud ground truth and must not be described as a fraud classifier.
