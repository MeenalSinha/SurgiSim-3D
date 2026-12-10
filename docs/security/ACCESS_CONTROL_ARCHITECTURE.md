# Access Control Architecture (Phase 12)

## Overview
SurgiSim-RT enforces defense-in-depth access control across the FastAPI HTTP layer, the Seven-Agent analytical pipeline, the FastAPI-to-QNX TCP bridge, and the native QNX IPC supervisor boundary.

## Trust Boundaries
1. **External Browser / API Client -> FastAPI (`backend/main.py`)**:
   - Protected routes require a valid JWT Bearer token (`Authorization: Bearer <token>`).
   - Tokens are validated for cryptographic signature, configured algorithm, `exp`, `nbf`, `iat`, `iss`, `aud`, `sub`, and `jti` claims (`backend/core/security.py`).
   - Account status (`is_active`) and role claims are verified against the persistent user repository (`backend/api/auth.py`).
   - Route-specific sliding-window rate limits (`RateLimitMiddleware`) guard `/v1/token`, `/v1/simulate`, and `/v1/report`.
   - Security response headers (`X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, `Cache-Control: no-store`, `Content-Security-Policy`) are attached to all HTTP responses.
2. **RBAC & Resource Ownership (`backend/core/rbac.py`, `backend/services/session_service.py`)**:
   - Permission dependencies (`require_permission(...)`) gate simulation, session management, audit reconstruction, system events, and admin user management.
   - Session state and reports enforce strict `owner_user_id` isolation (`403` on cross-user access; `admin` role or explicit `session:read_all` required for cross-user reads).
3. **FastAPI Bridge -> QNX Gateway (`backend/qnx_bridge/`)**:
   - Authenticated with HMAC-SHA256 (`SRT1` framing), monotonic sequence numbers, correlation ID matching, and persistent replay high-water mark seeding (`ReplayProtectionCache.seed_session_sequence`).
   - Fail-closed arbitration ensures QNX `BLOCK` or unavailability cannot be overridden by analytical agents.
4. **Native QNX Supervisor IPC (`qnx/src/ipc/qnx_ipc.c`, `qnx/apps/qnx_supervisor/main.c`)**:
   - Server-side `MsgReceive` captures `_msg_info.pid` and resolves peer `uid` via `ConnectClientInfo(info.scoid, &cinfo, 0)` on QNX Neutrino (`P58-004`).
   - Privileged IPC messages (`SURGISIM_MSG_FAULT_INHIBIT`, `SURGISIM_MSG_SHUTDOWN_REQUEST`) reject unauthenticated or non-matching-UID peers before state mutation.
