# SurgiSim-RT Deployment Guide (`v2.2.0`)

## 1. Environment Configuration

Copy [.env.example](file:///c:/Users/Meenal%20Sinha/Downloads/SurgiSim-3D/.env.example) to `.env`. Mandatory production variables validated by `backend/core/config.py`:

- `APP_ENV=production`
- `DATABASE_URL=postgresql+asyncpg://<user>:<password>@postgres:5432/<db>` (and matching `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`)
- `JWT_SECRET` (>= 32 characters; never use a static fallback)
- `BOOTSTRAP_ADMIN_USERNAME` and `BOOTSTRAP_ADMIN_PASSWORD`
- `RATE_LIMIT_LOGIN_PER_MIN`, `RATE_LIMIT_SIMULATE_PER_MIN`, `RATE_LIMIT_REPORT_PER_MIN`
- `QNX_BRIDGE_ENABLED`, `QNX_GATEWAY_HOST`, `QNX_GATEWAY_PORT`, `QNX_IPC_HMAC_KEY`, `QNX_EXPECTED_POLICY_VERSION`, `QNX_EXPECTED_POLICY_SHA256`
- `TRUST_PROXY_HEADERS` and `TRUSTED_PROXY_IPS`

## 2. Docker Compose Deployment

```bash
docker compose config -q
docker compose up -d --build
```

Startup order: `postgres` (`pg_isready`) -> `migrate` (`alembic upgrade head`) -> `backend` (`/v1/health/live`) -> `frontend` (Nginx `/api/` reverse proxy on port `8080`).

## 3. External QNX 8.0 Target

QNX SDP 8.0 (`qnx_supervisor`, `qnx_gateway`, `qnx_monitor`) runs outside standard Linux containers on a licensed QNX/QEMU target (`qnx/scripts/qemu/start_qemu.sh`). If unreachable or invalid, the backend fails closed (`FAIL_CLOSED`).
