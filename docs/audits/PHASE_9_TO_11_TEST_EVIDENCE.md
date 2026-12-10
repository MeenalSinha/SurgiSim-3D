# Phases 9–11 Test & Build Evidence — SurgiSim-RT

**Project:** SurgiSim-RT  
**Date:** 2026-12-10  
**Environment:** Windows 11 (`Python 3.14.2`, `Node.js v22.19.0`, `MSVC 19.50.35728.0` / `14.50.35717`, `CMake 4.2`, `PostgreSQL 17.0.9.0`, `SQLite` WAL via `aiosqlite 0.22.1`)

---

## 1. Test Execution Summary

| Test Suite / Command | Passed | Failed | Skipped | Blocked | Notes |
|---|---:|---:|---:|---:|---|
| **Phases 9–11 + `test_all.py`** (`pytest tests/test_all.py tests/test_phase9_bridge_and_arbitration.py tests/test_phase10_agents_and_config.py tests/test_phase11_database_and_ownership.py tests/test_cross_phase_integration.py -v`) | **80** | **0** | **0** | **0** | Completed in `6.69s`, exit `0` |
| **Live PostgreSQL 17** (`SURGISIM_PG_TEST_URL=postgresql+asyncpg://postgres@127.0.0.1:15432/surgisim_rt_test pytest tests/test_phase11_postgresql.py -v`) | **1** | **0** | **0** | **0** | Real `PostgreSQL 17.0.9.0` cluster (`initdb` + `pg_ctl`); Alembic, PL/pgSQL `audit_events` trigger, ownership, 8-task concurrency (`2.74s`) |
| **Complete Backend Suite** (`cd backend; pytest -q`) | **95** | **21** | **1** | **0** | `117` collected; `21` failures all in legacy `test_api.py`; `1` skipped (`test_phase11_postgresql.py` when `SURGISIM_PG_TEST_URL` unset) |
| **Native C Debug CTest** (`CMAKE_BUILD_TYPE=Debug`, `/W4 /WX`) | **4** | **0** | **1** | **QNX target** | `test_foundation`, `test_protocol`, `test_safety_and_telemetry`, `test_gateway_bridge` PASS; `test_qnx_ipc` `***Skipped` (exit `77`); `0.97s` |
| **Native C Release CTest** (`CMAKE_BUILD_TYPE=Release`, `/O2 /DNDEBUG /W4 /WX`) | **4** | **0** | **1** | **QNX target** | All 4 host suites PASS with `TEST_ASSERT` active under `/DNDEBUG`; `test_qnx_ipc` `***Skipped` (exit `77`); `0.75s` |
| **Frontend Build** (`cd frontend; npm run build`, Vite `v5.4.21`) | **1** | **0** | **0** | **0** | `680 modules transformed`, `0` errors |
| **QNX `qcc` / QEMU Live Gateway** | **0** | **0** | **0** | **ALL** | `check_qnx_env.ps1` exited `1` (QNX SDP 8.0 & QEMU not installed) |

---

## 2. Complete Triage of Legacy `backend/tests/test_api.py` (15 Passed, 21 Failed)
1. **Removed legacy unprefixed routes (4 failures -> 404):** `test_health_legacy`, `test_legacy_route_still_works`, `test_legacy_simulate_route`, `test_legacy_audit_route`.
2. **Intentional SurgiSim-RT branding update (1 failure):** `test_root` expects `"SurgiSim-3D API running"`, backend returns `"SurgiSim-RT API running"` (`v2.0.0`).
3. **Pre-existing Phase 0 schema assumptions (3 failures):** `test_demo_patient_loads` & `test_demo_anatomy_has_zones` look for top-level `critical_zones` (nested under `anatomy_model`); `test_response_has_all_required_fields` looks for `request_id` in JSON body (`correlation_id` + `X-Request-ID` header).
4. **Phase 11 Authentication & Ownership enforcement (11 failures -> 401):** `test_load_custom_patient_liver`, `test_load_invalid_organ_rejected`, `test_invalid_age_rejected`, `test_audit_log_returns_200`, `test_audit_log_schema`, `test_pagination_params`, `test_invalid_pagination_rejected`, `test_entries_have_compliance_decision`, `test_reset_returns_200`, `test_reset_clears_actions`, `test_simulate_within_limit` (now require Bearer JWT).
5. **Phase 9 Fail-Closed QNX behavior (2 failures):** `test_safe_action_approved` and `test_zone_hit_blocked` receive `FAIL_CLOSED` (`can_proceed=False`) when `qnx_bridge_enabled=True` and QNX gateway is offline.
