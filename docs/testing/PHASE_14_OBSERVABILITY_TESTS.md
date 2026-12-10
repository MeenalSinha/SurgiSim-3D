# Phase 14 Observability Tests

## Suite: `backend/tests/test_phase14_observability.py`
Verified inside the Phases 9–14 pytest run (`85 passed, 113 warnings in 8.67s`):
- End-to-end `correlation_id` propagation from `POST /v1/simulate` (`X-Correlation-ID` header and JSON payload) into `simulation_actions`, `audit_events`, and `system_events`.
- `GET /v1/audit/reconstruct/{correlation_id}` reconstructs matching action, audit, and system events and enforces session ownership (`403` for unauthorized researcher, `200` for owner or `auditor`/`admin`).
- `GET /v1/health` returns `200` when DB is healthy and **HTTP `503`** (`status="degraded"`) after `close_db()` clears `DatabaseManager`.
- `GET /v1/report` reconstructs complete session summary and action list directly from persisted SQL records across a simulated DB engine restart (`TD-012`), and enforces ownership (`403` on cross-user access).
- `GET /v1/system-events` records structured auth/simulation events and enforces `system:events_read` RBAC.
