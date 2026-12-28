# Phase 7.2 Hybrid Risk Engine Error Analysis

## Baseline

The original development evaluation had 39 disagreements among 60 scenarios:

- 32 expected-high under-escalations;
- 19 high-to-medium;
- 13 high-to-low;
- 7 medium-to-low;
- no low-risk over-escalation.

The refined evaluation has 6 disagreements among 60, with zero expected-high under-escalation.

## Root-cause findings

### Missing imperative credential pattern

Some credential messages used imperative wording not covered by the original rule, including “send it here” after a warning. The candidate catalogue adds this pattern while retaining negation-sensitive handling for genuine warnings.

### Weak or isolated support/contact evidence

Fake support callbacks and supplied phone numbers were individually weak. The candidate evidence grouping applies a bounded combination bonus only when both unverified-support and contact-request evidence are present.

### Weak account-action combinations

Account suspension/restriction plus urgency or reply action was commonly scored at 45 or below. Candidate evidence grouping raises the bounded strong combinations toward the 55 high threshold.

### Missing bill, sign-in and card-transaction URL text combinations

Some messages paired a bill, sign-in or card alert with a link but lacked a generic text indicator. Candidate additions detect these as strong contextual combinations without treating URL presence alone as malicious.

### Advance-fee, invoice, payment and social-pressure combinations

Refund fees, invoice deadlines, payment urgency and secrecy/authority pressure were represented too weakly by additive independent maxima. Candidate combination bonuses add bounded evidence only for the combined configured patterns.

### Context-poor uncertainty

Account-only and institution-plus-URL messages lacked sufficient actionable evidence. The candidate can abstain for these narrowly defined context-poor combinations while institution-plus-account or transaction notices remain low observed risk.

### Legitimate warning and notification protection

Candidate safe-context handling suppresses financial-data, payment, invoice and linked-verification patterns where the configured context is explicitly legitimate. OTP warnings, ordinary transaction notices and benign notification patterns remain low observed risk or abstain when too ambiguous.

## Disputed authored expectations

The remaining original-versus-refined disagreement set is development evidence only. It may include ambiguous or mixed legitimate/suspicious authored expectations. No expectations or held-out records were changed.

## Privacy and evidence safety

The scenario-level error tables include scenario IDs and matched indicators, not raw synthetic message text or live URL values.
