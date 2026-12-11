# Final Project Configuration Audit (Phases 0–20)

**Project:** SurgiSim-RT (`v2.2.0`)  
**Sources:** `backend/core/config.py`, `backend/db/url_config.py`, `.env.example`, `docker-compose.yml`, `qnx/config/`

| Setting | Source | Validation Rule | Default | Production Requirement | Secret Handling & Notes |
|---|---|---|---|---|---|
| `APP_ENV` | Env / `Settings.app_env` | `Literal["development","staging","production","test"]` | `"development"` | Explicit | In `test`, `get_settings()` passes `_env_file=None` (`FINAL-P12-001`) |
| `DATABASE_URL` / `POSTGRES_*` | Env / `resolve_database_url()` | `sqlite+aiosqlite://` or `postgresql+asyncpg://` | Local dev SQLite (`dev`/`test` only) | Mandatory (`DATABASE_URL` or `POSTGRES_*`) | `POSTGRES_PASSWORD` percent-encoded via `urllib.parse.quote_plus`; `alembic/env.py` decoupled from app secrets (`FINAL-P18-001`) |
| `JWT_SECRET` | Env / `SecretStr` | Length `>= 32` | `None` | Mandatory in `production`/`staging` | Never defaulted in prod; excluded from `migrate` container |
| `JWT_ALGORITHM` | `Settings.jwt_algorithm` | `Literal["HS256"]` | `"HS256"` | Fixed `HS256` | Mitigates `ecdsa` transitive advisory |
| `BOOTSTRAP_ADMIN_PASSWORD` | Env / `SecretStr` | Required to bootstrap admin | `None` | Explicit provisioning | Zero hardcoded fallback passwords; fail-closed if unset |
| `QNX_IPC_HMAC_KEY` | Env / `SecretStr` | Length `>= 32` | `None` | Mandatory when `qnx_bridge_enabled=True` in prod/staging | Ephemeral key only in isolated `benchmarks/common/benchmark_config.py` |
| `QNX_EXPECTED_POLICY_SHA256` | Env / `Settings` | Exact 64 hex chars | `None` | Mandatory when `qnx_bridge_enabled=True` in prod/staging | Mismatch triggers `FAIL_CLOSED` |
| `RATE_LIMIT_*_PER_MIN` | Env / `Settings` | Bounded integers (`ge=1`) | `15` / `60` / `30` | Configurable | Single-worker in-process limiter documented in `backend/Dockerfile` |
| `TRUST_PROXY_HEADERS` / `TRUSTED_PROXY_IPS` | Env / `Settings` | `bool` + IP allowlist | `False` / `127.0.0.1,::1` | Explicit in Nginx Compose | Prevents `X-Forwarded-For` spoofing |
