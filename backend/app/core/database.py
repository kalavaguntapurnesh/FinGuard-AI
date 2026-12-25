"""SQLAlchemy engine and explicitly scoped synchronous database sessions."""

from __future__ import annotations

from contextlib import contextmanager
from typing import Iterator

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from backend.app.core.artifact_integrity import MODEL_SHA256, RISK_CONFIG_SHA256
from backend.app.core.config import Settings
from backend.app.repositories.analysis_repository import ensure_model_version


class DatabaseRuntime:
    def __init__(self, settings: Settings, url: str | None = None) -> None:
        database_url = url or settings.database_url
        if not database_url:
            raise ValueError("A database URL is required to create DatabaseRuntime.")
        if database_url.startswith("sqlite"):
            self.engine = create_engine(
                database_url,
                connect_args={"check_same_thread": False},
                pool_pre_ping=True,
            )
        else:
            self.engine = create_engine(
                database_url,
                pool_size=settings.database_pool_size,
                max_overflow=settings.database_max_overflow,
                pool_timeout=settings.database_connection_timeout_seconds,
                pool_pre_ping=True,
                connect_args={
                    "connect_timeout": settings.database_connection_timeout_seconds,
                    "options": (
                        f"-c statement_timeout={settings.database_statement_timeout_ms}"
                    ),
                },
            )
        self.session_factory = sessionmaker(
            bind=self.engine,
            class_=Session,
            expire_on_commit=False,
            autoflush=False,
        )

    def check_connectivity(self) -> bool:
        try:
            with self.engine.connect() as connection:
                connection.execute(text("SELECT 1"))
            return True
        except SQLAlchemyError:
            return False

    def ensure_model_version_registered(self, service) -> bool:
        try:
            with self.session_factory.begin() as session:
                ensure_model_version(
                    session,
                    service.model_metadata,
                    service.risk_engine_version,
                    MODEL_SHA256,
                    RISK_CONFIG_SHA256,
                )
            return True
        except SQLAlchemyError:
            return False

    def dispose(self) -> None:
        self.engine.dispose()

    @contextmanager
    def session(self) -> Iterator[Session]:
        with self.session_factory() as session:
            yield session
