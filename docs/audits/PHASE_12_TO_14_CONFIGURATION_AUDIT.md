# Phase 12 to 14 Configuration Audit

## Centralized Security & Operational Settings (`backend/core/config.py`)
All new operational parameters added in Phases 12–14 are loaded via Pydantic `BaseSettings` with no hardcoded production secrets:
- `JWT_SECRET` (optional only in `development`/`test` via per-process CSPRNG `_EPHEMERAL_DEV_SECRET`; mandatory length `>= 32` in `production`/`staging`)
- `JWT_ALGORITHM` (`Literal["HS256"] = "HS256"`, preventing unconfigured asymmetric algorithm confusion)
- `JWT_ISSUER`, `JWT_AUDIENCE`, `ACCESS_TOKEN_EXPIRE_MINUTES`
- `BOOTSTRAP_ADMIN_USERNAME`, `BOOTSTRAP_ADMIN_PASSWORD` (no default password; minimum 12 chars enforced)
- `RATE_LIMIT_LOGIN_PER_MIN`, `RATE_LIMIT_SIMULATE_PER_MIN`, `RATE_LIMIT_REPORT_PER_MIN`, `RATE_LIMIT_MAX_BUCKETS` (bounded `OrderedDict` storage)
- `TRUST_PROXY_HEADERS` (defaults to `False`) and `TRUSTED_PROXY_IPS` (defaults to `"127.0.0.1,::1"`)
- `CORS_ORIGINS` (explicit allowlist; validated by `cors_origin_list`)
- `DATABASE_URL` (`sqlite+aiosqlite://` or `postgresql+asyncpg://`), `QNX_BRIDGE_*` settings

## Frontend Configuration (`frontend/src/utils/api.js`, `frontend/src/utils/geometry.js`)
- `VITE_API_BASE_URL` configures backend base URL externally.
- Organ catalog is fetched dynamically from `GET /v1/organs` with zero hardcoded `'liver'` fallback on empty/failed responses.
- `getOrganDimensions()` returns `null` when backend `anatomyModel.dimensions` are absent rather than substituting hardcoded fallback dimensions.
