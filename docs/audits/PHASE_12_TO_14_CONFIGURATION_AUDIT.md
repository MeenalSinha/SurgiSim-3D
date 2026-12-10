# Phase 12 to 14 Configuration Audit

## Centralized Settings (`backend/core/config.py`)
All new operational parameters added in Phases 12–14 are loaded via Pydantic `BaseSettings` with no hardcoded production secrets:
- `JWT_SECRET` (optional only in `dev`/`test` via per-process CSPRNG; mandatory in `production`)
- `JWT_ISSUER`, `JWT_AUDIENCE`, `JWT_ALGORITHM`, `ACCESS_TOKEN_EXPIRE_MINUTES`
- `BOOTSTRAP_ADMIN_USERNAME`, `BOOTSTRAP_ADMIN_PASSWORD` (no default password; minimum 12 chars enforced)
- `RATE_LIMIT_LOGIN_PER_MIN`, `RATE_LIMIT_SIMULATE_PER_MIN`, `RATE_LIMIT_REPORT_PER_MIN`
- `TRUST_PROXY_HEADERS` (defaults to `False`)
- `DATABASE_URL` (SQLite/PostgreSQL), `QNX_BRIDGE_*` settings

## Frontend Configuration (`frontend/src/utils/api.js`)
- `VITE_API_BASE_URL` configures backend base URL cleanly without hardcoded credentials or user tokens.
- Organ catalog is fetched dynamically from `GET /v1/organs`.
