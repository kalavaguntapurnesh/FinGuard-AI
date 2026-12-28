"""Exercise migration upgrade/downgrade/re-upgrade on the isolated test database."""

from __future__ import annotations

import os
from pathlib import Path
import sys

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import make_url

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.core.config import Settings


APPLICATION_TABLES = {
    "admin_users",
    "analysis_records",
    "audit_events",
    "feedback_records",
    "model_versions",
    "admin_sessions",
}
EXPECTED_REVISION = "20261228_0003"


def _assert_migrated(database_url: str) -> None:
    engine = create_engine(database_url)
    try:
        inspector = inspect(engine)
        tables = set(inspector.get_table_names())
        if not APPLICATION_TABLES.issubset(tables):
            raise RuntimeError("Migration did not create every application table.")
        with engine.connect() as connection:
            revision = connection.execute(
                text("SELECT version_num FROM alembic_version")
            ).scalar_one()
        if revision != EXPECTED_REVISION:
            raise RuntimeError("Test database is not at the expected migration head.")
        analysis_columns = {
            column["name"] for column in inspector.get_columns("analysis_records")
        }
        if {"message", "raw_message", "url", "raw_url"} & analysis_columns:
            raise RuntimeError("Analysis schema contains a prohibited raw-content column.")
        foreign_keys = inspector.get_foreign_keys("feedback_records")
        if not any(
            key["referred_table"] == "analysis_records"
            for key in foreign_keys
        ):
            raise RuntimeError("Feedback-to-analysis foreign key is missing.")
        unique_constraints = inspector.get_unique_constraints("feedback_records")
        if not any(
            constraint["column_names"] == ["analysis_id"]
            for constraint in unique_constraints
        ):
            raise RuntimeError("One-feedback-per-analysis constraint is missing.")
        feedback_columns = {
            column["name"] for column in inspector.get_columns("feedback_records")
        }
        if "consent_given" not in feedback_columns:
            raise RuntimeError("Persisted feedback consent column is missing.")
    finally:
        engine.dispose()


def verify_migration_lifecycle() -> None:
    settings = Settings()
    database_url = settings.test_database_url
    if not database_url:
        raise RuntimeError("TEST_DATABASE_URL is required.")
    url = make_url(database_url)
    development_url = (
        make_url(settings.database_url) if settings.database_url else None
    )
    if (
        url.host not in {"127.0.0.1", "localhost", "::1"}
        or not url.database
        or not url.database.endswith("_test")
        or (
            development_url is not None
            and url.render_as_string(hide_password=True)
            == development_url.render_as_string(hide_password=True)
        )
    ):
        raise RuntimeError(
            "Migration lifecycle is restricted to a separate loopback *_test database."
        )

    previous_override = os.environ.get("ALEMBIC_DATABASE_URL")
    os.environ["ALEMBIC_DATABASE_URL"] = database_url
    try:
        config = Config(str(PROJECT_ROOT / "alembic.ini"))
        command.upgrade(config, "head")
        _assert_migrated(database_url)

        command.downgrade(config, "base")
        engine = create_engine(database_url)
        try:
            remaining = set(inspect(engine).get_table_names()) & APPLICATION_TABLES
            if remaining:
                raise RuntimeError(
                    f"Downgrade left application tables behind: {sorted(remaining)}"
                )
        finally:
            engine.dispose()

        command.upgrade(config, "head")
        _assert_migrated(database_url)
    finally:
        if previous_override is None:
            os.environ.pop("ALEMBIC_DATABASE_URL", None)
        else:
            os.environ["ALEMBIC_DATABASE_URL"] = previous_override

    print(
        "PASS: test database migration upgrade, downgrade, re-upgrade, "
        "schema constraints, foreign keys and raw-content column checks."
    )


if __name__ == "__main__":
    verify_migration_lifecycle()
