"""Centralized validated configuration for SurgiSim-RT backend."""
from __future__ import annotations

from functools import lru_cache
import os
from pathlib import Path
from typing import Literal, Optional

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from db.url_config import build_postgres_url

_BACKEND_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """Typed, validated application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_env: Literal["development", "staging", "production", "test"] = "development"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"

    api_host: str = "0.0.0.0"
    api_port: int = Field(default=8000, ge=1, le=65535)
    cors_origins: str = "http://localhost:5173,http://localhost:3000,http://localhost"

    # Data & model configuration paths
    data_dir: Path = Field(default_factory=lambda: _BACKEND_ROOT / "data")
    anatomy_library_path: Optional[Path] = None
    clinical_guidelines_path: Optional[Path] = None
    compliance_rules_path: Optional[Path] = None
    risk_models_path: Optional[Path] = None
    explainability_templates_path: Optional[Path] = None
    demo_patient_path: Optional[Path] = None

    # Database
    database_url: str = f"sqlite+aiosqlite:///{(_BACKEND_ROOT / 'surgisim_rt.db').as_posix()}"
    postgres_host: Optional[str] = None
    postgres_port: int = Field(default=5432, ge=1, le=65535)
    postgres_db: Optional[str] = None
    postgres_user: Optional[str] = None
    postgres_password: Optional[SecretStr] = None
    sqlite_busy_timeout_ms: int = Field(default=5000, ge=100, le=60000)

    # QNX Bridge (Phase 9)
    qnx_bridge_enabled: bool = True
    qnx_gateway_host: str = "127.0.0.1"
    qnx_gateway_port: int = Field(default=9400, ge=1, le=65535)
    qnx_connect_timeout_ms: int = Field(default=500, ge=10, le=30000)
    qnx_request_timeout_ms: int = Field(default=1000, ge=10, le=30000)
    qnx_max_message_bytes: int = Field(default=16384, ge=256, le=65536)
    qnx_reconnect_backoff_ms: int = Field(default=200, ge=10, le=10000)
    qnx_replay_cache_capacity: int = Field(default=4096, ge=16, le=1000000)
    qnx_ipc_hmac_key: Optional[SecretStr] = None
    qnx_expected_policy_version: str = "1.0.0"
    qnx_expected_policy_sha256: Optional[str] = None

    # Security / Auth / Rate Limiting (Phase 12)
    jwt_secret: Optional[SecretStr] = None
    jwt_algorithm: Literal["HS256"] = "HS256"
    jwt_issuer: str = "surgisim-rt"
    jwt_audience: str = "surgisim-rt-api"
    access_token_expire_minutes: int = Field(default=60, ge=1, le=1440)
    bootstrap_admin_username: str = Field(default="admin", min_length=3, max_length=64)
    bootstrap_admin_password: Optional[SecretStr] = None
    rate_limit_login_per_min: int = Field(default=15, ge=1, le=1000)
    rate_limit_simulate_per_min: int = Field(default=60, ge=1, le=5000)
    rate_limit_report_per_min: int = Field(default=30, ge=1, le=1000)
    rate_limit_max_buckets: int = Field(default=10000, ge=100, le=1000000)
    trust_proxy_headers: bool = False
    trusted_proxy_ips: str = "127.0.0.1,::1"

    @field_validator("database_url")
    @classmethod
    def validate_database_url(cls, v: str) -> str:
        allowed = ("sqlite+aiosqlite://", "postgresql+asyncpg://")
        if not v.startswith(allowed):
            raise ValueError(
                f"database_url must start with one of {allowed}; got unsupported scheme"
            )
        return v

    @field_validator("qnx_gateway_host")
    @classmethod
    def validate_qnx_host(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("qnx_gateway_host must not be empty")
        return stripped

    @model_validator(mode="after")
    def resolve_and_validate_paths_and_secrets(self) -> "Settings":
        base_data = self.data_dir
        if not base_data.is_absolute():
            base_data = (_BACKEND_ROOT / base_data).resolve()
        self.data_dir = base_data

        defaults = {
            "anatomy_library_path": base_data / "anatomy_library.json",
            "clinical_guidelines_path": base_data / "clinical_guidelines.json",
            "compliance_rules_path": base_data / "compliance_rules.json",
            "risk_models_path": base_data / "risk_models.json",
            "explainability_templates_path": base_data / "explainability_templates.json",
            "demo_patient_path": base_data / "demo_patient.json",
        }
        for attr, default_path in defaults.items():
            val = getattr(self, attr)
            resolved = default_path if val is None else (
                val if val.is_absolute() else (_BACKEND_ROOT / val).resolve()
            )
            if not resolved.exists() or not resolved.is_file():
                raise ValueError(f"Mandatory configuration file missing for {attr}: {resolved}")
            setattr(self, attr, resolved)

        if "database_url" not in self.model_fields_set and self.postgres_host and self.postgres_user and self.postgres_db:
            pw = self.postgres_password.get_secret_value() if self.postgres_password else ""
            if not pw:
                raise ValueError("postgres_password is required when configuring PostgreSQL via POSTGRES_* fields")
            self.database_url = build_postgres_url(
                host=self.postgres_host,
                port=self.postgres_port,
                user=self.postgres_user,
                password=pw,
                db_name=self.postgres_db,
            )

        if self.app_env in {"production", "staging"}:
            if self.jwt_secret is None or len(self.jwt_secret.get_secret_value()) < 32:
                raise ValueError(
                    "jwt_secret (length >= 32) is mandatory in production/staging"
                )
            if self.qnx_bridge_enabled and (
                self.qnx_ipc_hmac_key is None
                or len(self.qnx_ipc_hmac_key.get_secret_value()) < 32
            ):
                raise ValueError(
                    "qnx_ipc_hmac_key (length >= 32) is mandatory when qnx_bridge_enabled=True in production/staging"
                )
            if self.qnx_bridge_enabled and (
                not self.qnx_expected_policy_sha256
                or len(self.qnx_expected_policy_sha256) != 64
            ):
                raise ValueError(
                    "qnx_expected_policy_sha256 (64-char SHA-256 hex) is mandatory when qnx_bridge_enabled=True in production/staging"
                )

        return self

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached validated Settings instance (ignores local .env when APP_ENV=test)."""
    if os.environ.get("APP_ENV", "").strip().lower() == "test":
        return Settings(_env_file=None)
    return Settings()


def reset_settings_cache() -> None:
    """Clear settings cache (for test isolation)."""
    get_settings.cache_clear()
