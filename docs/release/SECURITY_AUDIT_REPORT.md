# Security Audit Report (`v2.2.0`)

1. **Authentication & Secrets:** No hardcoded admin password (`TD-001`) or static JWT secret (`TD-002`) in source. Static secret scan found `0` private keys, API keys, or fallback credentials in code.
2. **RBAC & Session Isolation:** All protected `/v1/*` routes enforce `require_permission(...)` and session ownership (`403` on cross-user access), verified by `test_security_integration.py` and `sessions.spec.js`.
3. **QNX Bridge Security:** `SRT1` framing, constant-time `HMAC-SHA256`, bounded `ReplayCache` with DB high-water mark seeding across restarts, and fail-closed `DecisionArbitrator`.
4. **Database Immutability:** SQLite and PostgreSQL triggers enforce append-only `audit_events` and `system_events`.
5. **Containers & Frontend:** Non-root `appuser` in `backend/Dockerfile`, Nginx security headers (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`), production sourcemaps disabled by default (`VITE_SOURCEMAP=false`), and `npm audit --omit=dev` cleanly reports `0` vulnerabilities.
