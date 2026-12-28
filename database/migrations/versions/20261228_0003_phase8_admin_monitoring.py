"""Phase 8 administrator sessions, feedback review states and threat categories."""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

JSON_TYPE = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")


revision = "20261228_0003"
down_revision = "20261225_0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "analysis_records",
        sa.Column(
            "threat_category_ids",
            JSON_TYPE,
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
    )
    op.add_column(
        "analysis_records",
        sa.Column("threat_category_mapping_version", sa.String(length=100), nullable=True),
    )

    op.create_table(
        "admin_sessions",
        sa.Column("session_id", sa.Uuid(), nullable=False),
        sa.Column("admin_id", sa.Uuid(), nullable=False),
        sa.Column("token_digest", sa.String(length=64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["admin_id"],
            ["admin_users.admin_id"],
            name="fk_admin_sessions_admin_id_admin_users",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("session_id"),
        sa.UniqueConstraint("token_digest"),
    )
    op.create_index("ix_admin_sessions_admin_id", "admin_sessions", ["admin_id"])
    op.create_index("ix_admin_sessions_expires_at", "admin_sessions", ["expires_at"])

    op.execute("ALTER TABLE feedback_records DROP CONSTRAINT IF EXISTS ck_feedback_records_review_status")
    op.create_check_constraint(
        "ck_feedback_records_review_status",
        "feedback_records",
        "review_status IN ('pending', 'reviewed', 'dismissed', 'needs_investigation')",
    )
    op.execute("ALTER TABLE feedback_records DROP CONSTRAINT IF EXISTS ck_feedback_records_review_outcome")
    op.create_check_constraint(
        "ck_feedback_records_review_outcome",
        "feedback_records",
        "review_outcome IS NULL OR review_outcome IN ('accepted', 'rejected', 'inconclusive', 'dismissed', 'needs_investigation')",
    )


def downgrade() -> None:
    op.execute("ALTER TABLE feedback_records DROP CONSTRAINT IF EXISTS ck_feedback_records_review_outcome")
    op.create_check_constraint(
        "ck_feedback_records_review_outcome",
        "feedback_records",
        "review_outcome IS NULL OR review_outcome IN ('accepted', 'rejected', 'inconclusive')",
    )
    op.execute("ALTER TABLE feedback_records DROP CONSTRAINT IF EXISTS ck_feedback_records_review_status")
    op.create_check_constraint(
        "ck_feedback_records_review_status",
        "feedback_records",
        "review_status IN ('pending', 'reviewed', 'rejected')",
    )
    op.drop_index("ix_admin_sessions_expires_at", table_name="admin_sessions")
    op.drop_index("ix_admin_sessions_admin_id", table_name="admin_sessions")
    op.drop_table("admin_sessions")
    op.drop_column("analysis_records", "threat_category_mapping_version")
    op.drop_column("analysis_records", "threat_category_ids")
