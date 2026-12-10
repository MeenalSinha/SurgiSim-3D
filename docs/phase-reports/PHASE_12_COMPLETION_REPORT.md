# Phase 12 Completion Report — Security & Access Control

**Status:** COMPLETE (Host & Python verified; native QNX `ConnectClientInfo` execution BLOCKED pending QNX SDP 8.0 / QEMU)

## Implemented Deliverables
1. **Removed Hardcoded Admin Password (`TD-001`):** `backend/core/seeding.py` no longer falls back to `"surgisim_admin"`; requires explicit `BOOTSTRAP_ADMIN_PASSWORD` (>= 12 chars) or `--bootstrap` CLI.
2. **Removed Static JWT Fallback (`TD-002`):** `backend/core/security.py` uses `settings.jwt_secret` or an ephemeral CSPRNG key in dev/test and enforces `iss`, `aud`, `iat`, `nbf`, `exp`, `sub`, `jti`.
3. **RBAC & Account Lifecycle:** `backend/core/rbac.py`, `backend/api/auth.py`, `backend/main.py` enforce `admin`, `researcher`, and `auditor` permissions, active-account checks, `GET /v1/auth/me`, and `/v1/admin/users`.
4. **Hardened Rate Limiting & Headers:** `backend/middleware/rate_limit.py` & `backend/main.py` enforce per-route sliding-window limits, `Retry-After`, `trust_proxy_headers=False`, and HTTP security headers.
5. **Persistent Replay High-Water Mark (`P911-007`):** `SimulationActionRepository.get_action_high_water_marks()` seeds `ReplayProtectionCache` at FastAPI startup.
6. **QNX Native IPC Peer Auth (`P58-004`):** `qnx/src/ipc/qnx_ipc.c` and `qnx/apps/qnx_supervisor/main.c` capture `_msg_info.pid` + `ConnectClientInfo` UID on QNX and enforce UID authorization on `SURGISIM_MSG_FAULT_INHIBIT` and `SURGISIM_MSG_SHUTDOWN_REQUEST`.

## Verification Evidence
- `backend/tests/test_phase12_security.py` + Phases 9–14 suite: **85 passed in 8.67s**.
- QNX CMake Debug & Release host builds: **4/4 portable suites PASS** (`test_qnx_ipc` `***Skipped` on Windows).
