# Security Architecture & Threat Model — SurgiSim-RT

**Project:** SurgiSim-RT  
**Date:** 2026-12-10  
**Disclaimer:** SurgiSim-RT is a research prototype; this threat model establishes engineering security controls and does not claim medical-device regulatory certification.

---

## 1. Trust Boundaries

1. **TB-1 (Browser <-> FastAPI):** Untrusted public/client network. Protected by HTTPS/TLS, CORS allowlist, Pydantic v2 validation, JWT auth, RBAC, and rate limiting.
2. **TB-2 (FastAPI <-> Database):** Authenticated internal data boundary. Protected by parameterized queries, least-privilege DB roles, and append-only audit constraints.
3. **TB-3 (FastAPI <-> QNX Gateway):** Host-to-RTOS boundary. Protected by framing bounds, HMAC-SHA256 message authentication (or mTLS), monotonic sequence numbers, and fail-closed timeout handling.
4. **TB-4 (QNX Gateway <-> QNX Supervisor):** Native QNX microkernel IPC (`MsgSend`/`MsgReceive`/`MsgReply`). Protected by QNX process isolation and `procmgr` abilities.

---

## 2. Threat Analysis & Mitigations

| Threat | Vector | Mitigation |
|---|---|---|
| **Unauthorized Simulation / Hardcoded Admin** | Phase 0 `App.jsx` auto-login (`surgisim_admin`) & unprotected endpoints | Remove frontend auto-login; require explicit login; protect all patient/session/audit/report/reset routes; bootstrap admin via env/secret file only. |
| **Token Forgery / Theft** | Phase 0 static `JWT_SECRET` fallback; `localStorage` | Mandatory CSPRNG `JWT_SECRET` at startup (no fallback); short-lived JWTs; strict CSP & `HttpOnly` cookie option. |
| **Privilege Escalation / Cross-Session Access** | User A passing User B's `session_id` | Enforce RBAC (`admin`, `researcher`, `auditor`) and verify `session.owner_user_id == current_user.user_id` on every session route. |
| **Malformed Action Requests** | `NaN`, `Inf`, out-of-bounds coords, oversized JSON | Strict Pydantic v2 `Field` bounds + `math.isfinite` + `RiskAnalysisAgent` finite check + `qnx_gateway` C-level validation. |
| **Replay & Tampering on Host-QNX IPC** | Re-sending an old `ALLOW` frame or modifying coordinates in transit | Monotonic `sequence_num` + `request_id` replay cache + HMAC-SHA256 over header & payload. |
| **Policy Substitution / Config Tampering** | Modifying `compliance_rules.json` or `risk_models.json` | Startup schema validation + canonical `policy_sha256` parity check between Host and QNX; mismatch triggers `FAIL_CLOSED`. |
| **Audit-Log Tampering** | Overwriting `audit_entries` (`INSERT OR REPLACE` in Phase 0) | Append-only `AUDIT_EVENTS` table (`UPDATE`/`DELETE` revoked/blocked by trigger). |
| **Resource Exhaustion / DoS** | Flooding `/v1/token` or `/v1/simulate` | Rate limiting on both `/v1/token` and `/v1/simulate`; bounded `payload_len` (`<= 16 KB`) in `qnx_gateway`; bounded `max_sessions`. |


---

## Phase 12 Threat Mitigations Implemented
- **Hardcoded Default Admin Password (`TD-001`):** Removed `"surgisim_admin"` fallback from `backend/core/seeding.py` and auto-login from `frontend/src/App.jsx`; requires `BOOTSTRAP_ADMIN_PASSWORD` (>= 12 chars) or `--bootstrap`.
- **Static JWT Fallback (`TD-002`):** Replaced with per-process CSPRNG `_EPHEMERAL_DEV_SECRET` in dev/test and mandatory `JWT_SECRET` in production, plus `iss`, `aud`, `iat`, `nbf`, `exp`, `sub`, `jti` claim validation (`backend/core/security.py`).
- **RBAC & Account Deactivation (`backend/core/rbac.py`, `backend/api/auth.py`):** Enforces least-privilege permissions across `admin`, `researcher`, and `auditor`, and blocks deactivated users (`403`).
- **Rate-Limit & Header Hardening (`backend/middleware/rate_limit.py`, `backend/main.py`):** Route-specific limits (`/v1/token`, `/v1/simulate`, `/v1/report`), `trust_proxy_headers=False`, and HTTP security headers.
- **Persistent Replay High-Water Mark (`P911-007`):** Startup `lifespan` seeds `ReplayProtectionCache` from persisted `MAX(qnx_sequence)` per session.
- **Native QNX Peer Auth (`P58-004`):** `qnx_ipc.c` and `qnx_supervisor/main.c` capture `_msg_info.pid` + `ConnectClientInfo` UID on QNX for privileged IPC (`SURGISIM_MSG_FAULT_INHIBIT`, `SURGISIM_MSG_SHUTDOWN_REQUEST`); host-compiled (`BLOCKED` for live QNX execution).
