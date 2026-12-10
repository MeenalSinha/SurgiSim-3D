"""Hardened JWT authentication and password hashing (TD-002 resolved)."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import secrets
from typing import Any, Optional
import uuid

from jose import JWTError, jwt
from passlib.context import CryptContext

from core.config import get_settings

# Ephemeral per-process CSPRNG key used ONLY in development/test when JWT_SECRET is unset.
# Never a static committed fallback; invalidates tokens on restart and cannot be guessed from git.
_EPHEMERAL_DEV_SECRET: str = secrets.token_urlsafe(48)

pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")


def _get_signing_key() -> tuple[str, str, str, str, int]:
    settings = get_settings()
    if settings.jwt_secret is not None:
        key = settings.jwt_secret.get_secret_value()
    elif settings.app_env in {"production", "staging"}:
        raise RuntimeError("JWT_SECRET is mandatory in production/staging")
    else:
        key = _EPHEMERAL_DEV_SECRET
    return (
        key,
        settings.jwt_algorithm,
        settings.jwt_issuer,
        settings.jwt_audience,
        settings.access_token_expire_minutes,
    )


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)


def create_access_token(
    data: dict[str, Any],
    expires_delta: Optional[timedelta] = None,
) -> str:
    key, alg, iss, aud, default_exp_mins = _get_signing_key()
    now = datetime.now(timezone.utc)
    expire = now + (expires_delta if expires_delta is not None else timedelta(minutes=default_exp_mins))

    to_encode = {
        **data,
        "iss": iss,
        "aud": aud,
        "iat": int(now.timestamp()),
        "nbf": int(now.timestamp()),
        "exp": int(expire.timestamp()),
        "jti": str(uuid.uuid4()),
    }
    return jwt.encode(to_encode, key, algorithm=alg)


def decode_access_token(token: str) -> Optional[dict[str, Any]]:
    key, alg, iss, aud, _ = _get_signing_key()
    try:
        header = jwt.get_unverified_header(token)
    except JWTError:
        return None
    if header.get("alg") != alg:
        return None

    try:
        payload = jwt.decode(
            token,
            key,
            algorithms=[alg],
            issuer=iss,
            audience=aud,
            options={
                "require_exp": True,
                "require_iat": True,
                "require_nbf": True,
                "require_sub": True,
            },
        )
        return payload
    except JWTError:
        return None
