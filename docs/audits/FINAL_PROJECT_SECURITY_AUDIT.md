# Final Project Security Audit (Phases 0–20)

**Project:** SurgiSim-RT (`v2.2.0`)  
**Audit Date:** 2026-12-11

1. **Authentication & Bootstrapping:** No default admin password or static JWT fallback exists (`test_no_default_admin_created_without_bootstrap_password` verified after `FINAL-P12-001`). Passwords hashed with `pbkdf2_sha256`; token expiration and `HS256` algorithm strictly enforced.
2. **Authorization & Ownership:** All protected `/v1/*` routes enforce `require_permission(...)` RBAC (`admin`, `researcher`, `auditor`), cross-user session/report isolation (`403`), and last-active-admin protection.
3. **Host-to-QNX Bridge:** `SRT1` binary framing, constant-time `HMAC-SHA256`, bounded `ReplayProtectionCache` seeded from database high-water marks across restarts, policy SHA-256 verification, and fail-closed `DecisionArbitrator`.
4. **Native IPC Peer Authorization:** Implemented via `_msg_info.pid` + `ConnectClientInfo` UID verification in `qnx/src/ipc/qnx_ipc.c` and `qnx_supervisor` (host-compiled cleanly; native execution **BLOCKED** pending QNX 8.0 SDK).
5. **Database & Containers:** Append-only SQL triggers on `audit_events` and `system_events` enforced in SQLite and PostgreSQL `17.9`; `backend/Dockerfile` runs as non-root `appuser`; `migrate` runs isolated from `JWT_SECRET`/`QNX_*` (`FINAL-P18-001`); Nginx adds `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy` with sourcemaps disabled by default.
6. **Dependency & Secret Scanning:**
   - Static secret scan: **0 leaks**.
   - `npm audit --omit=dev`: **0 production vulnerabilities** (fixed 5 via `npm audit fix`).
   - `pip_audit -r backend/requirements.txt`: **3 advisories** (`python-jose 3.5.0` `PYSEC-2026-4298`, `ecdsa 0.19.2` `PYSEC-2026-1325`); no upstream fix available, and ECDSA signing is disabled by `Settings.jwt_algorithm == "HS256"` (mitigated exception tracked for future `PyJWT` migration).
