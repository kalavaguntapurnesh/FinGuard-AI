# Risk Refinement Report

The final Phase 4.1 configuration remains `phase4-refined-risk-v1`. It retains:

- 25-point medium threshold.
- 55-point high threshold.
- Maximum 100 heuristic index.
- Maximum 10-point historical spam support only with at least 20 financial text points.
- URL evidence as bounded structural contribution.

Legitimate OTP and transaction-context rules have zero risk points. They prevent credential-request and transaction-notification false escalation where the text explicitly establishes a warning or transaction-review context.

Short context-poor messages may abstain; malformed URLs alone may also abstain when no financial text evidence exists. Low observed risk is not safety.
