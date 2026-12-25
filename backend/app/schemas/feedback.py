"""Bounded structured feedback schemas with no free-text message field."""

from __future__ import annotations

from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


FeedbackCategory = Literal[
    "suspected_scam",
    "believed_legitimate",
    "unsure",
    "incorrect_risk_assessment",
    "explanation_unclear",
    "recommendation_not_helpful",
]
PerceivedRisk = Literal[
    "LOW_OBSERVED_RISK",
    "MEDIUM_RISK",
    "HIGH_RISK",
    "INSUFFICIENT_EVIDENCE",
]


class FeedbackRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    analysis_id: UUID
    capability_token: str = Field(
        min_length=32,
        max_length=128,
        pattern=r"^[A-Za-z0-9_-]+$",
    )
    feedback_type: FeedbackCategory
    perceived_risk: PerceivedRisk | None = None
    consent: Literal[True]

    def __repr_args__(self):
        return (
            item
            for item in super().__repr_args__()
            if item[0] != "capability_token"
        )


class FeedbackResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    feedback_id: UUID
    status: Literal["received_for_review"]
