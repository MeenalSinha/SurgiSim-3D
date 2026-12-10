# Phase 9 to 14 Configuration Audit

## Consolidated Configuration Inventory (`backend/core/config.py`)
All operational, security, database, and QNX-bridge parameters are validated through Pydantic `BaseSettings` (`Settings`) at startup with zero hardcoded production secrets.

| Setting | Env Variable | Default | Validation / Constraint | Missing-Value Behavior |
|---|---|---|---|---|
| Environment | `APP_ENV` | `"development"` | `Literal["development", "staging", "production", "test"]` | Defaults to `development` |
| Database URL | `DATABASE_URL` | SQLite local file | Must start with `sqlite+aiosqlite://` or `postgresql+asyncpg://` | Uses local SQLite dev DB |
| SQLite busy timeout | `SQLITE_BUSY_TIMEOUT_MS` | `5000` | `100 <= v <= 60000` | Uses `5000` ms |
| JSON config dir & files | `DATA_DIR`, `*_PATH` | `backend/data/*.json` | Must exist as regular files (`ValueError` on missing file) | Raises `ValueError` |
| QNX Bridge Toggle | `QNX_BRIDGE_ENABLED` | `True` | Boolean | Fail-closed when enabled & offline |
| QNX Gateway Host / Port | `QNX_GATEWAY_HOST`, `QNX_GATEWAY_PORT` | `127.0.0.1`, `9400` | Non-empty host, port `1..65535` | Raises `ValueError` |
| QNX Timeouts & Bounds | `QNX_CONNECT_TIMEOUT_MS`, `QNX_REQUEST_TIMEOUT_MS`, `QNX_MAX_MESSAGE_BYTES` | `500`, `1000`, `16384` | Bounded integer ranges | Raises `ValueError` |
| QNX Replay Cache Capacity | `QNX_REPLAY_CACHE_CAPACITY` | `4096` | `16 <= v <= 1000000` | Seeded from DB on startup (`P911-007`) |
| QNX HMAC Key | `QNX_IPC_HMAC_KEY` | `None` | Length `>= 32` bytes mandatory in `production`/`staging` or at send | Fails closed (`HMAC_KEY_MISSING`) |
| Policy Identity | `QNX_EXPECTED_POLICY_VERSION`, `QNX_EXPECTED_POLICY_SHA256` | `"1.0.0"`, `None` | 64-char SHA-256 hex mandatory when QNX enabled in `production`/`staging` | Rejects mismatched policy |
| JWT Secret & Algorithm | `JWT_SECRET`, `JWT_ALGORITHM` | `None`, `"HS256"` | `JWT_ALGORITHM` restricted to `"HS256"`; `JWT_SECRET` (`>=32`) mandatory in `production`/`staging`; dev/test uses per-process CSPRNG `_EPHEMERAL_DEV_SECRET` | Raises `RuntimeError` in prod/staging |
| JWT Claims | `JWT_ISSUER`, `JWT_AUDIENCE`, `ACCESS_TOKEN_EXPIRE_MINUTES` | `"surgisim-rt"`, `"surgisim-rt-api"`, `60` | `1 <= exp <= 1440` | Validated on every token decode |
| Admin Bootstrap | `BOOTSTRAP_ADMIN_USERNAME`, `BOOTSTRAP_ADMIN_PASSWORD` | `"admin"`, `None` | Password `>= 12` chars; never falls back to default password (`TD-001`) | Skips admin creation; warns explicitly |
| Rate Limits & Capacity | `RATE_LIMIT_*_PER_MIN`, `RATE_LIMIT_MAX_BUCKETS` | `15` / `60` / `30`, `10000` | Positive bounds; `OrderedDict` LRU + expiry eviction (`P12-002`) | Process-local only (single-worker assumption documented) |
| Proxy Trust | `TRUST_PROXY_HEADERS`, `TRUSTED_PROXY_IPS` | `False`, `"127.0.0.1,::1"` | `X-Forwarded-For` honored ONLY when enabled & peer in `trusted_proxy_ips` | Uses direct peer IP |
| CORS Allowlist | `CORS_ORIGINS` | Local dev origins | Parsed via `cors_origin_list` | Restricted allowlist |

## Frontend Configuration (`frontend/src/utils/api.js`, `frontend/src/utils/geometry.js`)
- `VITE_API_BASE_URL` configures backend base URL externally without hardcoded credentials or tokens.
- `SessionManager` fetches organ catalog from `GET /v1/organs` with zero hardcoded `'liver'` fallback (`P13-002`).
- `getOrganDimensions()` returns `null` when dimensions are absent (`P13-004`); `getZoneDisplayRadius()` enforces `1:1` risk-radius parity (`TD-006`).
