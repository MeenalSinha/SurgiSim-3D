# Phase 12 Completion Report — Security & Access Control

**Status:** PASS WITH WARNINGS (Host & Python verified; native QNX `ConnectClientInfo` execution BLOCKED pending QNX SDP 8.0 / QEMU)

## Implemented Deliverables
1. **Removed Hardcoded Admin Password (`TD-001`):** `backend/core/seeding.py` requires explicit `BOOTSTRAP_ADMIN_PASSWORD` (`>= 12` chars) or `--bootstrap` CLI and handles concurrent bootstrap idempotently.
2. **Hardened JWT Configuration (`TD-002`):** `backend/core/security.py` & `backend/core/config.py` restrict `jwt_algorithm` to `"HS256"`, require `JWT_SECRET` in production/staging, use per-process CSPRNG `_EPHEMERAL_DEV_SECRET` in dev/test, and validate `iss`, `aud`, `iat`, `nbf`, `exp`, `sub`, `jti`.
3. **RBAC & Admin Account Protection (`P12-001`):** `backend/core/rbac.py`, `backend/api/auth.py`, `backend/main.py` enforce `admin`, `researcher`, and `auditor` permissions, reject deactivated users (`403`), and prevent self-deactivation or deactivation of the last active administrator (`409`).
4. **Bounded Rate Limiting & Proxy Security (`P12-002`):** `backend/middleware/rate_limit.py` uses bounded `OrderedDict` storage (`max_buckets=10000`), trusted-proxy IP filtering (`trusted_proxy_ips`), and `Retry-After` responses; `backend/main.py` attaches `Content-Security-Policy` and production-only HSTS.
5. **Persistent Replay High-Water Mark (`P911-007`):** `SimulationActionRepository.get_action_high_water_marks()` seeds `ReplayProtectionCache` at FastAPI startup.
6. **QNX Native IPC Peer Auth (`P58-004`):** `qnx/src/ipc/qnx_ipc.c` and `qnx/apps/qnx_supervisor/main.c` capture `_msg_info.pid` + `ConnectClientInfo` UID on QNX and enforce UID authorization on `SURGISIM_MSG_FAULT_INHIBIT` and `SURGISIM_MSG_SHUTDOWN_REQUEST`.

## Verification Evidence
- `backend/tests/test_phase12_security.py` inside Phases 1–14 suite: **87 passed in 8.10s**.
- QNX CMake Debug (`0.20s`) & Release (`0.20s`): **4/4 portable host suites PASS** (`test_qnx_ipc` `***Skipped` on Windows).
