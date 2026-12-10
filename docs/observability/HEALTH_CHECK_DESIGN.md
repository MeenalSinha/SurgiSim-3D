# Deep Health & Readiness Check Design (Phase 14)

## `GET /v1/health`
Implemented in `backend/main.py` as an active readiness/liveness probe:
- **Database Check:** Executes `SELECT 1` through `DatabaseManager.session()` (`backend/db/engine.py`).
  - If `DatabaseManager` is uninitialized (`close_db()` calls `clear_db_manager()`) or the query fails, `/v1/health` returns **HTTP `503`** with `"status": "degraded"` and `"database": {"status": "unavailable", ...}`.
- **QNX Bridge Check:** Probes `qnx_bridge.health_check()` (when enabled/configured) and reports `"qnx_bridge"` status (`"ready"`, `"unavailable"`, or `"disabled"`). Fail-closed simulation policy ensures unavailable QNX never yields `ALLOW`.
- **Response Fields:** `status`, `service`, `version`, `database`, `qnx_bridge`, `timestamp`.
