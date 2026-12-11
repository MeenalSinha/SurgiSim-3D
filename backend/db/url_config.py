"""Lightweight database URL resolver for migrations and runtime settings (no app-secret coupling)."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Mapping, Optional
from urllib.parse import quote_plus

_BACKEND_ROOT = Path(__file__).resolve().parent.parent
_ALLOWED_SCHEMES = ("sqlite+aiosqlite://", "postgresql+asyncpg://")


def build_postgres_url(
    *,
    host: str,
    port: int,
    user: str,
    password: str,
    db_name: str,
) -> str:
    """Safely construct an asyncpg URL with percent-encoded userinfo for reserved characters."""
    enc_user = quote_plus(user)
    enc_pass = quote_plus(password)
    return f"postgresql+asyncpg://{enc_user}:{enc_pass}@{host}:{port}/{db_name}"


def resolve_database_url(
    *,
    configured_url: Optional[str] = None,
    env: Optional[Mapping[str, str]] = None,
) -> str:
    """Resolve SQLAlchemy async database URL without requiring unrelated app secrets."""
    source = env if env is not None else os.environ
    url = (configured_url or "").strip() or source.get("DATABASE_URL", "").strip()
    if url:
        if not url.startswith(_ALLOWED_SCHEMES):
            raise ValueError(f"database_url must start with one of {_ALLOWED_SCHEMES}; got unsupported scheme")
        return url

    pg_host = source.get("POSTGRES_HOST", "").strip()
    pg_user = source.get("POSTGRES_USER", "").strip()
    pg_pass = source.get("POSTGRES_PASSWORD", "")
    pg_db = source.get("POSTGRES_DB", "").strip()
    if pg_host and pg_user and pg_db:
        if not pg_pass:
            raise ValueError("POSTGRES_PASSWORD is required when configuring PostgreSQL via POSTGRES_* variables")
        pg_port = int(source.get("POSTGRES_PORT", "5432"))
        return build_postgres_url(host=pg_host, port=pg_port, user=pg_user, password=pg_pass, db_name=pg_db)

    app_env = source.get("APP_ENV", "development").strip().lower()
    if app_env in {"production", "staging"}:
        raise ValueError("DATABASE_URL (or POSTGRES_HOST/USER/PASSWORD/DB) is mandatory in production/staging")

    return f"sqlite+aiosqlite:///{(_BACKEND_ROOT / 'surgisim_rt.db').as_posix()}"
