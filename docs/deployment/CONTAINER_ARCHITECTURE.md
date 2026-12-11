# Container Architecture (Phase 18)

- **Backend (`backend/Dockerfile`):** `python:3.12-slim`, non-root `appuser`, pinned `requirements.txt`, `--workers 1`, `--timeout-graceful-shutdown 15`, healthcheck against `GET /v1/health/live` via `urllib.request`.
- **Frontend (`frontend/Dockerfile`):** Multi-stage `node:20-alpine` (`npm ci --no-audit --no-fund`, `VITE_API_URL=/api`, production sourcemaps disabled by default) -> `nginx:1.27-alpine` with SPA fallback, `/api/` reverse proxy to `backend:8000`, security headers, `/nginx-health`.
- **Database (`docker-compose.yml`):** Pinned `postgres:17.2-alpine` with named volume `surgisim_pg_data` and `pg_isready` healthcheck, plus one-shot `migrate` service (`alembic upgrade head`).
- **QNX Separation:** QNX SDP 8.0 / QEMU runs externally on a licensed QNX host/target (`QNX_GATEWAY_HOST`, `QNX_GATEWAY_PORT`) and is never simulated inside Linux containers.
