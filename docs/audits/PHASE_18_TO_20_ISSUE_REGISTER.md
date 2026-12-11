# Phases 18–20 Issue Register

| ID | Phase | Severity | Component | Root Cause / Finding | Resolution | Status |
|---|---|---|---|---|---|---|
| P18-001 | 18 | High | `docker-compose.yml` | Used `DB_PATH`, `curl /health` (missing in slim image), lacked `postgres` and `migrate` services | Replaced with `postgres:17.2-alpine`, one-shot `migrate` (`alembic upgrade head`), `DATABASE_URL`, and `python urllib` `/v1/health/live` | **FIXED AND VERIFIED (`docker compose config -q`)** |
| P18-002 | 18 | High | `frontend/Dockerfile`, `vite.config.js` | Used Yarn `--frozen-lockfile`, hardcoded `localhost:8000`, exposed prod sourcemaps | Switched to `npm ci --no-audit --no-fund`, Nginx `/api/` reverse proxy + security headers, sourcemaps disabled by default | **FIXED AND VERIFIED** |
| P18-003 | 18 | Medium | `qnx/scripts/qemu/` | `start_qemu.sh` did not track `PID_FILE` expected by `stop_qemu.sh` | Added PID tracking, log capture, TCP readiness probe, and graceful `SIGTERM`/`SIGKILL` shutdown | **FIXED (Execution BLOCKED without QNX SDK)** |
| P19-001 | 19 | Critical | `frontend/package-lock.json` | `npm audit --omit=dev` flagged 5 vulns (`cross-spawn` critical, `axios`/`form-data` high) | Ran `npm audit fix` and re-verified `0` prod vulnerabilities + Vitest `11/11` + Vite build | **FIXED AND VERIFIED** |
| P19-002 | 19 | Medium | `backend/requirements.txt` | `pip_audit` flagged `python-jose 3.5.0` / `ecdsa 0.19.2` with no upstream fix | Verified `Settings.jwt_algorithm` enforces `HS256`-only (ECDSA disabled) and documented `PyJWT` migration path | **MITIGATED & DOCUMENTED** |
| P19-003 | 19 | High | `docs/API.md`, `docs/DEPLOYMENT.md`, versions | Legacy `/health`/`/simulate` routes, `SECRET_KEY`/`DB_PATH` names, mixed `2.1.0`/`1.0.0` versions | Updated docs to `/v1/`, `Settings` names, and unified `2.2.0` across backend & frontend | **FIXED AND VERIFIED** |
| P18-BLK-1 | 18–20 | Blocker (Env) | Host Docker / QNX SDP 8.0 | Docker Desktop Linux Engine offline; `qcc`/`mkqnximage`/`qemu-system-x86_64` not installed | Disclosed honestly as **BLOCKED** across release & submission docs | **BLOCKED (Environment)** |
