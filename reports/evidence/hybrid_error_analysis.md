# Hybrid Error Analysis

The original low agreement has several causes:

- The evaluator previously used lowercase risk labels in some recommendation and ablation code while the engine emitted uppercase canonical labels.
- Rules were broader than exact-authored expectations and did not cover all institution, payee, refund and social-pressure paraphrases.
- Context-only institution and account indicators have low or zero points and should not dominate expected high-risk categories.
- The original 60 development cohort contains no genuinely benign category.
- Several authored expectations are ambiguous or describe mixed legitimate and suspicious context.
- URL presence and URL parsing are separate evidence and were not tuned as dominant financial-fraud evidence.

The complete confusion matrix and disagreement list are recorded in `reports/phase4/phase4_1_development_error_analysis.json`. The matrix identifies high-risk under-escalation and medium/low mismatches without changing authored expectations.

Terminology correction: the original confusion matrix contains 32 total high-risk under-escalations (19 high-to-medium and 13 high-to-low). The existing JSON's `under_escalation_expected_high: 13` is the high-to-low subset; it is not the total. The original evidence was preserved without metric or expectation changes.
