"""Persist explicit consent for structured feedback.

Revision ID: 20261225_0002
Revises: 20261225_0001
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "20261225_0002"
down_revision = "20261225_0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "feedback_records",
        sa.Column(
            "consent_given",
            sa.Boolean(),
            nullable=False,
            server_default=sa.true(),
        ),
    )
    op.alter_column(
        "feedback_records",
        "consent_given",
        server_default=None,
    )
    op.create_check_constraint(
        "ck_feedback_records_consent_given",
        "feedback_records",
        "consent_given IS TRUE",
    )


def downgrade() -> None:
    op.drop_constraint(
        "ck_feedback_records_consent_given",
        "feedback_records",
        type_="check",
    )
    op.drop_column("feedback_records", "consent_given")
