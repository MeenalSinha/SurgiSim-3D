# RBAC Permission Matrix (Phase 12)

Implemented in `backend/core/rbac.py` and enforced via `require_permission(Permission.*)` in `backend/main.py`.

| Permission | `admin` | `researcher` | `auditor` | Endpoint(s) |
|---|---|---|---|---|
| `simulation:execute` | Yes | Yes | No | `POST /v1/simulate` |
| `session:create` | Yes | Yes | No | `POST /v1/sessions`, `POST /v1/session/reset` |
| `session:read_own` | Yes | Yes | Yes | `GET /v1/sessions`, `GET /v1/sessions/{id}`, `GET /v1/state`, `GET /v1/report` |
| `session:read_all` | Yes | No | Yes | Cross-user `GET /v1/sessions/{id}`, `GET /v1/report` |
| `session:delete_own` | Yes | Yes | No | `DELETE /v1/sessions/{id}` |
| `audit:read` | Yes | Yes | Yes | `GET /v1/audit`, `GET /v1/audit/reconstruct/{correlation_id}` |
| `system:events_read` | Yes | No | Yes | `GET /v1/system-events` |
| `user:manage` | Yes | No | No | `POST /v1/admin/users`, `PATCH /v1/admin/users/{username}/status` |

## Fail-Closed Enforcement
- Inactive accounts (`is_active=False`) are rejected with HTTP `403` even if holding a previously issued non-expired token (`get_current_user_record`).
- Unrecognized roles map to an empty permission set (`frozenset()`), denying all permissioned routes.
