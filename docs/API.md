# SurgiSim-RT REST API Reference (`v2.2.0`)

All API endpoints are served under the `/v1` prefix (legacy unprefixed endpoints are removed).  
Protected routes require `Authorization: Bearer <JWT>` and enforce RBAC (`admin`, `researcher`, `auditor`) plus session ownership.

## 1. Authentication & Monitoring

| Method & Path | Permission | Description |
|---|---|---|
| `GET /` | Public | API root banner (`status`, `version`) |
| `GET /v1/health/live` | Public | Lightweight container liveness probe (`{"status":"alive"}`) |
| `GET /v1/health` | Public | Deep readiness probe (DB connectivity, QNX bridge state, policy hash/version; returns `503` if DB unavailable) |
| `POST /v1/token` | Public (Rate-limited) | OAuth2 password login returning `access_token` (`HS256` JWT) and `user` |
| `GET /v1/auth/me` | Authenticated | Current authenticated user profile and role |

## 2. Anatomy & Session Management

| Method & Path | Permission | Description |
|---|---|---|
| `GET /v1/organs` | Authenticated | Synthetic anatomical catalog (`liver`, `brain`, `heart`, etc.) |
| `GET /v1/sessions` | `SESSION_READ` | List sessions owned by current user (or all for `admin`/`auditor`) |
| `POST /v1/sessions` | `SESSION_WRITE` | Create a new isolated simulation session (`session_id`, `organ`) |
| `GET /v1/sessions/{session_id}` | `SESSION_READ` | Retrieve session state and action history (enforces ownership -> `403` on cross-user access) |
| `DELETE /v1/sessions/{session_id}` | `SESSION_DELETE` | Delete owned session |
| `GET /v1/patient/demo` | `SESSION_READ` | Retrieve synthetic demo patient profile |
| `POST /v1/patient/load` | `SESSION_WRITE` | Load patient profile and generate synthetic anatomy model |
| `POST /v1/reset` | `SESSION_WRITE` | Reset owned session state |

## 3. Simulation & Independent QNX Arbitration

| Method & Path | Permission | Description |
|---|---|---|
| `POST /v1/simulate` | `SIMULATE_EXECUTE` (Rate-limited) | Runs 7 analytical agents + QNX safety supervisor bridge (`SRT1` + `HMAC-SHA256`) + fail-closed `DecisionArbitrator`. Returns `compliance_status` (`APPROVED`, `FLAGGED`, `BLOCKED`, `FAIL_CLOSED`), `can_proceed`, `risk_score`, `explanation`, `arbitration`, and `correlation_id`. |

## 4. Auditability, Reports & Administration

| Method & Path | Permission | Description |
|---|---|---|
| `GET /v1/audit-log` | `AUDIT_READ` | Paginated append-only audit events for a session |
| `GET /v1/audit/reconstruct/{correlation_id}` | `AUDIT_READ` | Reconstruct correlated action, QNX decision, audit, and system events |
| `GET /v1/system-events` | `SYSTEM_EVENTS_READ` | Recent system/security events (admin/auditor) |
| `GET /v1/report` | `REPORT_READ` (Rate-limited) | Durable post-simulation report reconstructed from persistent DB records |
| `GET /v1/admin/users` | `ADMIN_USERS` | List user accounts (`admin` only) |
| `POST /v1/admin/users` | `ADMIN_USERS` | Create user account (`admin` only) |
| `PATCH /v1/admin/users/{username}/status` | `ADMIN_USERS` | Activate/deactivate user (prevents self- or last-admin deactivation) |
