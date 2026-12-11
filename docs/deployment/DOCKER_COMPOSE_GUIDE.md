# Docker Compose Guide

1. Copy `.env.example` to `.env` and populate mandatory secrets (`POSTGRES_PASSWORD`, `JWT_SECRET`, `BOOTSTRAP_ADMIN_PASSWORD`, and `QNX_IPC_HMAC_KEY` / `QNX_EXPECTED_POLICY_SHA256` if connecting to a live QNX gateway).
2. Validate syntax: `docker compose config -q`
3. Build & start: `docker compose up -d --build`
4. Verify services: `docker compose ps` (`postgres` healthy -> `migrate` exited 0 -> `backend` healthy -> `frontend` healthy).
5. Access UI at `http://localhost:8080` (Nginx proxies `/api/` to `backend:8000`).
6. Shutdown cleanly: `docker compose down` (retain `surgisim_pg_data` volume).
