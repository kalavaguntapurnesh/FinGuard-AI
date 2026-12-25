"""Create privacy-safe persistence and provenance tables.

Revision ID: 20261225_0001
Revises:
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "20261225_0001"
down_revision = None
branch_labels = None
depends_on = None

JSON_TYPE = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")


def upgrade() -> None:
    op.create_table(
        "admin_users",
        sa.Column("admin_id", sa.Uuid(), nullable=False),
        sa.Column("username", sa.String(length=64), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("role", sa.String(length=32), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "role IN ('administrator', 'reviewer')",
            name="ck_admin_users_role",
        ),
        sa.PrimaryKeyConstraint("admin_id"),
        sa.UniqueConstraint("username"),
    )
    op.create_table(
        "model_versions",
        sa.Column("model_version_id", sa.Uuid(), nullable=False),
        sa.Column("model_identifier", sa.String(length=100), nullable=False),
        sa.Column("algorithm", sa.String(length=100), nullable=False),
        sa.Column("artifact_sha256", sa.String(length=64), nullable=False),
        sa.Column(
            "risk_configuration_version", sa.String(length=100), nullable=False
        ),
        sa.Column(
            "risk_configuration_sha256", sa.String(length=64), nullable=False
        ),
        sa.Column("classification_threshold", sa.Float(), nullable=False),
        sa.Column("score_type", sa.String(length=64), nullable=False),
        sa.Column(
            "registered_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "classification_threshold >= 0 AND classification_threshold <= 1",
            name="ck_model_versions_threshold",
        ),
        sa.PrimaryKeyConstraint("model_version_id"),
        sa.UniqueConstraint(
            "artifact_sha256",
            "risk_configuration_sha256",
            name="uq_model_versions_artifact_risk",
        ),
    )
    op.create_table(
        "analysis_records",
        sa.Column("analysis_id", sa.Uuid(), nullable=False),
        sa.Column("request_identifier", sa.String(length=64), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("analysis_status", sa.String(length=32), nullable=False),
        sa.Column("risk_level", sa.String(length=32), nullable=False),
        sa.Column("risk_index", sa.Integer(), nullable=True),
        sa.Column("spam_prediction", sa.String(length=8), nullable=True),
        sa.Column("spam_score", sa.Float(), nullable=True),
        sa.Column("spam_score_type", sa.String(length=64), nullable=False),
        sa.Column("model_version_id", sa.Uuid(), nullable=False),
        sa.Column(
            "risk_configuration_version", sa.String(length=100), nullable=False
        ),
        sa.Column("processing_duration_ms", sa.Float(), nullable=False),
        sa.Column("financial_indicator_ids", JSON_TYPE, nullable=False),
        sa.Column("feedback_capability_digest", sa.String(length=64), nullable=True),
        sa.Column(
            "feedback_capability_expires_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
        sa.CheckConstraint(
            "risk_level IN ('LOW_OBSERVED_RISK', 'MEDIUM_RISK', 'HIGH_RISK', "
            "'INSUFFICIENT_EVIDENCE')",
            name="ck_analysis_records_risk_level",
        ),
        sa.CheckConstraint(
            "risk_index IS NULL OR (risk_index >= 0 AND risk_index <= 100)",
            name="ck_analysis_records_risk_index",
        ),
        sa.CheckConstraint(
            "spam_prediction IS NULL OR spam_prediction IN ('spam', 'ham')",
            name="ck_analysis_records_spam_prediction",
        ),
        sa.CheckConstraint(
            "spam_score IS NULL OR (spam_score >= 0 AND spam_score <= 1)",
            name="ck_analysis_records_spam_score",
        ),
        sa.CheckConstraint(
            "processing_duration_ms >= 0",
            name="ck_analysis_records_processing_duration",
        ),
        sa.ForeignKeyConstraint(
            ["model_version_id"],
            ["model_versions.model_version_id"],
            name="fk_analysis_records_model_version_id_model_versions",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("analysis_id"),
        sa.UniqueConstraint("feedback_capability_digest"),
        sa.UniqueConstraint("request_identifier"),
    )
    op.create_index(
        "ix_analysis_records_created_at", "analysis_records", ["created_at"]
    )
    op.create_index(
        "ix_analysis_records_risk_level", "analysis_records", ["risk_level"]
    )
    op.create_index(
        "ix_analysis_records_model_version",
        "analysis_records",
        ["model_version_id"],
    )
    op.create_table(
        "feedback_records",
        sa.Column("feedback_id", sa.Uuid(), nullable=False),
        sa.Column("analysis_id", sa.Uuid(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("feedback_type", sa.String(length=40), nullable=False),
        sa.Column("perceived_risk", sa.String(length=32), nullable=True),
        sa.Column(
            "review_status",
            sa.String(length=16),
            server_default="pending",
            nullable=False,
        ),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("reviewer_id", sa.Uuid(), nullable=True),
        sa.Column("review_outcome", sa.String(length=16), nullable=True),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "feedback_type IN ('suspected_scam', 'believed_legitimate', 'unsure', "
            "'incorrect_risk_assessment', 'explanation_unclear', "
            "'recommendation_not_helpful')",
            name="ck_feedback_records_type",
        ),
        sa.CheckConstraint(
            "perceived_risk IS NULL OR perceived_risk IN "
            "('LOW_OBSERVED_RISK', 'MEDIUM_RISK', 'HIGH_RISK', "
            "'INSUFFICIENT_EVIDENCE')",
            name="ck_feedback_records_perceived_risk",
        ),
        sa.CheckConstraint(
            "review_status IN ('pending', 'reviewed', 'rejected')",
            name="ck_feedback_records_review_status",
        ),
        sa.CheckConstraint(
            "review_outcome IS NULL OR review_outcome IN "
            "('accepted', 'rejected', 'inconclusive')",
            name="ck_feedback_records_review_outcome",
        ),
        sa.ForeignKeyConstraint(
            ["analysis_id"],
            ["analysis_records.analysis_id"],
            name="fk_feedback_records_analysis_id_analysis_records",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["reviewer_id"],
            ["admin_users.admin_id"],
            name="fk_feedback_records_reviewer_id_admin_users",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("feedback_id"),
        sa.UniqueConstraint("analysis_id", name="uq_feedback_records_analysis"),
    )
    op.create_index(
        "ix_feedback_records_review_status", "feedback_records", ["review_status"]
    )
    op.create_index(
        "ix_feedback_records_created_at", "feedback_records", ["created_at"]
    )
    op.create_index(
        "ix_feedback_records_reviewer_id",
        "feedback_records",
        ["reviewer_id"],
    )
    op.create_table(
        "audit_events",
        sa.Column("event_id", sa.Uuid(), nullable=False),
        sa.Column("event_type", sa.String(length=64), nullable=False),
        sa.Column("actor_identifier", sa.Uuid(), nullable=True),
        sa.Column("target_type", sa.String(length=32), nullable=False),
        sa.Column("target_identifier", sa.Uuid(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("outcome", sa.String(length=16), nullable=False),
        sa.Column("metadata", JSON_TYPE, nullable=False),
        sa.CheckConstraint(
            "outcome IN ('success', 'failure', 'rejected', 'unavailable')",
            name="ck_audit_events_outcome",
        ),
        sa.ForeignKeyConstraint(
            ["actor_identifier"],
            ["admin_users.admin_id"],
            name="fk_audit_events_actor_identifier_admin_users",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("event_id"),
    )
    op.create_index("ix_audit_events_created_at", "audit_events", ["created_at"])
    op.create_index(
        "ix_audit_events_target",
        "audit_events",
        ["target_type", "target_identifier"],
    )
    op.create_index(
        "ix_audit_events_actor_identifier",
        "audit_events",
        ["actor_identifier"],
    )


def downgrade() -> None:
    op.drop_index("ix_audit_events_target", table_name="audit_events")
    op.drop_index("ix_audit_events_actor_identifier", table_name="audit_events")
    op.drop_index("ix_audit_events_created_at", table_name="audit_events")
    op.drop_table("audit_events")
    op.drop_index("ix_feedback_records_created_at", table_name="feedback_records")
    op.drop_index(
        "ix_feedback_records_review_status", table_name="feedback_records"
    )
    op.drop_index(
        "ix_feedback_records_reviewer_id", table_name="feedback_records"
    )
    op.drop_table("feedback_records")
    op.drop_index(
        "ix_analysis_records_model_version", table_name="analysis_records"
    )
    op.drop_index("ix_analysis_records_risk_level", table_name="analysis_records")
    op.drop_index("ix_analysis_records_created_at", table_name="analysis_records")
    op.drop_table("analysis_records")
    op.drop_table("model_versions")
    op.drop_table("admin_users")
