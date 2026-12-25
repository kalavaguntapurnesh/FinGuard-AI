# Problem Definition

## Context

Banking customers may receive SMS messages that impersonate financial institutions or manipulate them into unsafe actions. FinGuard AI is a defensive decision-support prototype that combines conventional SMS classification with financial-fraud indicators and static URL characteristics.

## Stakeholders

- Primary: banking customers.
- Secondary: fraud analysts, consumer-protection teams and system administrators.

## Objectives

1. Analyse suspicious SMS messages.
2. Classify SMS spam using reproducible machine-learning models.
3. Identify financial-fraud indicators.
4. Analyse only static URL characteristics.
5. Combine evidence through a documented hybrid risk engine.
6. Explain assessments using actual evidence.
7. Provide protective recommendations.
8. Support optional feedback and administrator review.
9. Monitor operational reliability.
10. Produce genuine, reproducible technical-evaluation evidence.

## System boundary

The system will not visit, execute, resolve or open suspicious URLs. It will not assert definitive message authenticity, live reputation or guaranteed safety. HTTPS is not treated as proof of safety.

## Research questions

- RQ1: How effectively do traditional machine-learning models classify SMS spam?
- RQ2: How well do historical SMS classifiers generalise to contemporary phishing messages?
- RQ3: Does integrating fraud and static URL evidence improve financial-risk assessment over ML-only and rule-only approaches?
- RQ4: Can model-compatible explainability provide faithful, understandable explanations?
- RQ5: Can the integrated system meet defined reliability, latency, scalability and reproducibility requirements?

## Falsifiable hypotheses

- H1: A tuned Linear SVM or other experimentally selected model will achieve a higher compatible validation F1 than the provisional baseline.
- H2: Historical classifiers will show a measurable generalisation change on independently frozen contemporary data.
- H3: The hybrid configuration will outperform compatible ML-only and rule-only baselines in its declared financial-risk target, or a reportable null result will be retained.
- H4: Explanations generated from actual feature, rule and URL evidence will be more understandable than an unexplainable baseline in approved scenario-based or participant evaluation.
- H5: The integrated system will meet the provisional acceptance targets, or the unmet targets and root causes will be disclosed.

Hypothesis outcomes require actual data and may be accepted or rejected. No superiority is assumed.

