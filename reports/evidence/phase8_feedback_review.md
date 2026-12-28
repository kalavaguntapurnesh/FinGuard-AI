# Phase 8 Human Feedback Review

The existing structured feedback table is reused. It retains:

- `feedback_type`
- `perceived_risk`
- consent
- original submission timestamp
- review status
- review outcome
- reviewer identifier
- review timestamp

Supported review states are `pending`, `reviewed`, `dismissed` and `needs_investigation`.

Reviewing an item creates an append-only audit event and preserves the original customer submission. It does not retrain the model or alter risk, indicators, datasets or thresholds.
