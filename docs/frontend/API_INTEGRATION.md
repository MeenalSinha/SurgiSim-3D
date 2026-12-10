# Frontend API Integration (Phase 13)

Implemented in `frontend/src/utils/api.js` using Axios with Vite proxy / environment-configured base URL (`VITE_API_BASE_URL`, defaulting to `http://127.0.0.1:8000` only when unset in local Vite dev, and relative `/v1` when proxied).

## Integrated Endpoints
- `POST /v1/token` — `loginUser(username, password)` (form-urlencoded OAuth2 login; stores JWT in `sessionStorage` / memory header).
- `GET /v1/auth/me` — `fetchCurrentUser()`
- `GET /v1/health` — `fetchHealth()` (displays deep readiness + QNX bridge status; handles `503` degraded responses)
- `GET /v1/organs` — `fetchOrgans()` (populates organ selector dynamically from backend `anatomy_library.json` instead of hardcoding)
- `GET /v1/sessions` / `POST /v1/sessions` / `DELETE /v1/sessions/{id}` — Session lifecycle (`SessionManager.jsx`)
- `GET /v1/state` / `POST /v1/patient/load` / `POST /v1/session/reset` — Active patient & session state
- `POST /v1/simulate` — Dispatches `{ x, y, z, action_type, session_id }` and consumes full `arbitration`, `qnx_decision`, `correlation_id`, `risk`, `compliance`, and `explanation`
- `GET /v1/audit` / `GET /v1/audit/reconstruct/{correlation_id}` — Audit log and full correlation trace (`AuditLog.jsx`)
- `GET /v1/report` — Durable DB-reconstructed session report (`ReportModal.jsx`)
