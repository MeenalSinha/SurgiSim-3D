# Phase 12 to 14 Issue Register

| ID | Phase | Description | Status | Resolution / Evidence |
|---|---|---|---|---|
| `TD-001` | 12 | Hardcoded default admin password (`"surgisim_admin"`) in seeding and `App.jsx` | FIXED AND VERIFIED | Removed fallback in `backend/core/seeding.py` & `frontend/src/App.jsx`; requires `BOOTSTRAP_ADMIN_PASSWORD` (>= 12 chars) or `--bootstrap`; verified by `test_phase12_security.py` & `phase13_workstation.test.jsx`. |
| `TD-002` | 12 | Hardcoded static JWT fallback secret | FIXED AND VERIFIED | Replaced with `settings.jwt_secret` or per-process CSPRNG `_EPHEMERAL_DEV_SECRET` in `backend/core/security.py`; verified by `test_phase12_security.py`. |
| `TD-006` | 13 | 3D critical zone spheres rendered at `0.7 * radius` causing visual boundary mismatch | FIXED AND VERIFIED | Added `getZoneDisplayRadius(zone)` (`1:1` parity) in `frontend/src/utils/geometry.js` & `OrganViewer.jsx`; verified by `phase13_workstation.test.jsx`. |
| `TD-012` | 14 | `/v1/report` relied on transient in-memory state instead of durable DB reconstruction | FIXED AND VERIFIED | Implemented `SessionService.generate_durable_report()` from persisted SQL rows; verified across DB restart in `test_phase14_observability.py`. |
| `TD-013` | 14 | Lacked deep `/v1/health` readiness failure (`503`) and correlation trace reconstruction | FIXED AND VERIFIED | Implemented `close_db()` -> `clear_db_manager()`, `503` DB probe, `system_events` (`0002_system_events.py`), and `GET /v1/audit/reconstruct/{correlation_id}`. |
| `P58-004` | 12 | QNX native IPC peer authentication missing on privileged messages | FIXED (HOST COMPILED); NATIVE QNX BLOCKED | Added `ConnectClientInfo` / `_msg_info` peer UID checks in `qnx_ipc.c` & `qnx_supervisor/main.c`. Host Debug/Release builds pass; live QNX execution BLOCKED pending QNX SDP 8.0 / QEMU. |
| `P911-007` | 12 | Replay protection sequence cache reset on backend restart | FIXED AND VERIFIED | `SimulationActionRepository.get_action_high_water_marks()` seeds `ReplayProtectionCache` during `lifespan`; verified in `test_phase12_security.py`. |
| `TD-005` | Legacy | 21 tests in `backend/tests/test_api.py` expect unauthenticated legacy Phase 0 routes | OPEN (DEFERRED TO PHASE 15) | Intentionally preserved unmodified in Phases 12–14 scope (`21 failed, 100 passed, 1 skipped` in full pytest). |
