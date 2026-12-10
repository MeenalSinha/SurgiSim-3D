# Phase 12 Security Tests

## Suite: `backend/tests/test_phase12_security.py`
Verified inside the Phases 9–14 pytest run (`85 passed, 113 warnings in 8.67s`):
- Rejects static fallback JWT secret (`TD-002` — ephemeral CSPRNG dev secret differs per process; wrong `iss`/`aud`/signature rejected with `401`).
- Verifies explicit admin bootstrap (`TD-001` — no default `"surgisim_admin"` password seeded when `BOOTSTRAP_ADMIN_PASSWORD` is unset; weak passwords `< 12` chars rejected).
- Enforces RBAC permission matrix (`admin`, `researcher`, `auditor` roles; `auditor` cannot call `POST /v1/simulate`; `researcher` cannot call `/v1/admin/users` or `/v1/system-events`; deactivated accounts receive `403`).
- Verifies route-specific rate limiting (`429` + `Retry-After`) and `trust_proxy_headers=False` ignoring spoofed `X-Forwarded-For`.
- Verifies security headers (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Cache-Control`, `Content-Security-Policy`).
- Verifies persistent replay high-water mark seeding (`P911-007` — `ReplayProtectionCache.seed_session_sequence` rejects stale lower sequences after simulated restart).

## Native C Peer-Auth Verification (`P58-004`)
- `qnx/src/ipc/qnx_ipc.c`, `qnx/include/surgisim/ipc/qnx_ipc.h`, `qnx/apps/qnx_supervisor/main.c` compiled cleanly in CMake Debug (`0.41s`) and Release (`0.36s`); `4/4` portable host suites passed, `test_qnx_ipc` `***Skipped` on non-QNX host. Live QNX `ConnectClientInfo` runtime execution remains `BLOCKED` pending QNX SDP 8.0 / QEMU.
