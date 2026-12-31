"""Environment-backed configuration for the local FastAPI service."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal
from urllib.parse import urlparse

from pydantic import AliasChoices, Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        populate_by_name=True,
    )

    app_name: str = Field(
        default="FinGuard AI",
        validation_alias=AliasChoices("APP_NAME", "app_name"),
    )
    app_version: str = Field(
        default="0.1.0",
        validation_alias=AliasChoices("APP_VERSION", "app_version"),
    )
    app_env: str = Field(
        default="development",
        validation_alias=AliasChoices("APP_ENV", "app_env"),
    )
    api_prefix: str = Field(
        default="/api/v1",
        validation_alias=AliasChoices("API_PREFIX", "api_prefix"),
    )
    api_host: str = Field(
        default="127.0.0.1",
        validation_alias=AliasChoices("API_HOST", "api_host"),
    )
    api_port: int = Field(
        default=8000,
        ge=1,
        le=65535,
        validation_alias=AliasChoices("API_PORT", "api_port"),
    )
    log_level: str = Field(
        default="INFO",
        validation_alias=AliasChoices("LOG_LEVEL", "log_level"),
    )
    cors_origins: str = Field(
        default="http://localhost:5173,http://127.0.0.1:5173",
        validation_alias=AliasChoices("CORS_ORIGINS", "cors_origins"),
    )
    max_sms_length: int = Field(
        default=2000,
        ge=1,
        le=2000,
        validation_alias=AliasChoices("MAX_SMS_LENGTH", "max_sms_length"),
    )
    max_request_body_bytes: int = Field(
        default=16384,
        ge=1024,
        le=65536,
        validation_alias=AliasChoices(
            "MAX_REQUEST_BODY_BYTES", "max_request_body_bytes"
        ),
    )
    model_artifact_path: Path = Field(
        default=Path("models/phase3/selected_pipeline.joblib"),
        validation_alias=AliasChoices("MODEL_ARTIFACT_PATH", "model_artifact_path"),
    )
    model_metadata_path: Path = Field(
        default=Path("models/phase3/model_metadata.json"),
        validation_alias=AliasChoices("MODEL_METADATA_PATH", "model_metadata_path"),
    )
    model_lock_path: Path = Field(
        default=Path("models/phase3/locked_experiment.json"),
        validation_alias=AliasChoices("MODEL_LOCK_PATH", "model_lock_path"),
    )
    risk_config_path: Path = Field(
        default=Path("configs/phase4_risk.yaml"),
        validation_alias=AliasChoices("RISK_CONFIG_PATH", "risk_config_path"),
    )
    indicator_config_path: Path = Field(
        default=Path("configs/financial_indicators.yaml"),
        validation_alias=AliasChoices(
            "INDICATOR_CONFIG_PATH", "indicator_config_path"
        ),
    )
    request_timeout_seconds: float = Field(
        default=15.0,
        gt=0,
        le=120,
        validation_alias=AliasChoices(
            "REQUEST_TIMEOUT_SECONDS", "request_timeout_seconds"
        ),
    )
    max_concurrent_analyses: int = Field(
        default=8,
        ge=1,
        le=64,
        validation_alias=AliasChoices(
            "MAX_CONCURRENT_ANALYSES", "max_concurrent_analyses"
        ),
    )
    database_enabled: bool = Field(
        default=False,
        validation_alias=AliasChoices("DATABASE_ENABLED", "database_enabled"),
    )
    database_url: str | None = Field(
        default=None,
        validation_alias=AliasChoices("DATABASE_URL", "database_url"),
    )
    test_database_url: str | None = Field(
        default=None,
        validation_alias=AliasChoices(
            "TEST_DATABASE_URL", "test_database_url"
        ),
    )
    database_pool_size: int = Field(
        default=5,
        ge=1,
        le=20,
        validation_alias=AliasChoices("DATABASE_POOL_SIZE", "database_pool_size"),
    )
    database_max_overflow: int = Field(
        default=5,
        ge=0,
        le=20,
        validation_alias=AliasChoices(
            "DATABASE_MAX_OVERFLOW", "database_max_overflow"
        ),
    )
    database_connection_timeout_seconds: int = Field(
        default=5,
        ge=1,
        le=30,
        validation_alias=AliasChoices(
            "DATABASE_CONNECTION_TIMEOUT_SECONDS",
            "database_connection_timeout_seconds",
        ),
    )
    database_statement_timeout_ms: int = Field(
        default=5000,
        ge=100,
        le=60000,
        validation_alias=AliasChoices(
            "DATABASE_STATEMENT_TIMEOUT_MS",
            "database_statement_timeout_ms",
        ),
    )
    analysis_persistence_policy: Literal["best_effort", "required"] = Field(
        default="best_effort",
        validation_alias=AliasChoices(
            "ANALYSIS_PERSISTENCE_POLICY", "analysis_persistence_policy"
        ),
    )
    data_retention_days: int = Field(
        default=30,
        ge=1,
        le=365,
        validation_alias=AliasChoices("DATA_RETENTION_DAYS", "data_retention_days"),
    )
    allow_retention_deletion: bool = Field(
        default=False,
        validation_alias=AliasChoices(
            "ALLOW_RETENTION_DELETION", "allow_retention_deletion"
        ),
    )
    admin_session_ttl_minutes: int = Field(
        default=480,
        ge=5,
        le=1440,
        validation_alias=AliasChoices(
            "ADMIN_SESSION_TTL_MINUTES",
            "admin_session_ttl_minutes",
        ),
    )

    @field_validator("api_prefix")
    @classmethod
    def normalize_api_prefix(cls, value: str) -> str:
        cleaned = "/" + value.strip("/")
        if cleaned == "/":
            raise ValueError("API prefix must not be empty.")
        return cleaned

    @field_validator("cors_origins")
    @classmethod
    def validate_cors_origins(cls, value: str) -> str:
        origins = [origin.strip() for origin in value.split(",") if origin.strip()]
        if not origins or "*" in origins:
            raise ValueError("CORS origins must be explicit; wildcard is not allowed.")
        if any(not origin.startswith(("http://", "https://")) for origin in origins):
            raise ValueError("CORS origins must be absolute HTTP(S) origins.")
        return ",".join(origins)

    @field_validator("log_level")
    @classmethod
    def normalize_log_level(cls, value: str) -> str:
        normalized = value.upper()
        if normalized not in {"CRITICAL", "ERROR", "WARNING", "INFO", "DEBUG"}:
            raise ValueError("Unsupported log level.")
        return normalized

    @model_validator(mode="after")
    def reject_development_defaults_outside_local_mode(self) -> "Settings":
        loopback_hosts = {"127.0.0.1", "localhost", "::1"}
        for name, value in (
            ("database_url", self.database_url),
            ("test_database_url", self.test_database_url),
        ):
            if value is None:
                continue
            parsed = urlparse(value)
            compose_database = (
                name == "database_url"
                and self.app_env.casefold() == "container"
                and parsed.hostname == "postgres"
            )
            if parsed.hostname not in loopback_hosts and not compose_database:
                raise ValueError("Database URLs must use a loopback host.")
            if parsed.scheme != "postgresql+psycopg":
                raise ValueError("PostgreSQL URLs must use the Psycopg 3 driver.")
        if self.api_env_is_production and "*" in self.allowed_cors_origins:
            raise ValueError("Wildcard CORS is not permitted.")
        if self.database_enabled and not self.database_url:
            raise ValueError("DATABASE_URL is required when database is enabled.")
        if self.analysis_persistence_policy == "required" and not self.database_enabled:
            raise ValueError(
                "Required analysis persistence cannot be used with the database disabled."
            )
        return self

    @property
    def api_env_is_production(self) -> bool:
        return self.app_env.casefold() in {"production", "prod"}

    @property
    def allowed_cors_origins(self) -> list[str]:
        return [origin for origin in self.cors_origins.split(",") if origin]

    def resolve_project_path(self, configured_path: Path) -> Path:
        return (PROJECT_ROOT / configured_path).resolve()


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
