# Authentication Implementation (Phase 12)

## Credential & Bootstrap Policy
- **No Hardcoded Default Admin Password (`TD-001` Resolved):** `backend/core/seeding.py` no longer embeds a static fallback password (`"surgisim_admin"` removed). Initial admin provisioning occurs only when `BOOTSTRAP_ADMIN_PASSWORD` (>= 12 characters) is explicitly provided in environment/settings or via `python -m backend.core.seeding --bootstrap`.
- **Password Hashing:** Salted `bcrypt` via `passlib` (`backend/core/security.py`).
- **Frontend Auth Flow (`frontend/src/components/LoginView.jsx`):** Auto-login on mount and embedded default credentials in `App.jsx` have been removed. Users must explicitly sign in via `/v1/token`.

## JWT Lifecycle & Hardening (`TD-002` Resolved)
- **Secret Management (`backend/core/config.py`, `backend/core/security.py`):**
  - Production/staging requires explicit `JWT_SECRET`.
  - In `dev`/`test` environments, if `JWT_SECRET` is omitted, a per-process CSPRNG key (`_EPHEMERAL_DEV_SECRET = secrets.token_urlsafe(48)`) is generated at startup — zero static secrets exist in source code.
- **Claims Enforced:**
  - `sub` (username), `role` (`admin` | `researcher` | `auditor`), `iss` (`settings.jwt_issuer`), `aud` (`settings.jwt_audience`), `iat`, `nbf`, `exp`, and `jti` (UUIDv4).
- **Endpoints:**
  - `POST /v1/token` — OAuth2 password form login; verifies password hash and `is_active`; returns `access_token`, `token_type`, `role`, `username`.
  - `GET /v1/auth/me` — Returns authenticated user identity, role, active status, and effective permission set.
  - `POST /v1/admin/users` / `PATCH /v1/admin/users/{username}/status` — Admin-only user creation and activation/deactivation.
