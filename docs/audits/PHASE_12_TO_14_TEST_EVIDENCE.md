# Phase 12 to 14 Test Evidence

All results below were directly executed and observed after the final edits.

## 1. Backend Scoped Suite (Phases 1–14)
- **Command:** `pytest tests/test_all.py tests/test_phase9_bridge_and_arbitration.py tests/test_phase10_agents_and_config.py tests/test_phase11_database_and_ownership.py tests/test_phase12_security.py tests/test_phase14_observability.py tests/test_cross_phase_integration.py -q`
- **Result:** **87 passed, 119 warnings in 8.10s** (`0` failed, `0` skipped, exit code `0`).

## 2. Complete Backend Suite (Including Legacy `test_api.py` & Optional `test_phase11_postgresql.py`)
- **Command:** `pytest -q` (without `SURGISIM_PG_TEST_URL`)
- **Result:** **22 failed, 101 passed, 1 skipped, 143 warnings in 10.44s** (exit code `1`).
- **Breakdown:**
  - All `22 failed` are exclusively legacy Phase 0 assertions in `tests/test_api.py` (unauthenticated requests returning `401`, legacy `"SurgiSim-3D API running"` root string, `/v1/health` reporting `"degraded"` when QNX is enabled & offline, legacy `/health` & `/audit-log` 404s).
  - `1 skipped` is `tests/test_phase11_postgresql.py` when `SURGISIM_PG_TEST_URL` is unset.

## 3. Live PostgreSQL 17 Integration Test
- **Environment:** Ephemeral PostgreSQL `17` (`127.0.0.1:15433`), `SURGISIM_PG_TEST_URL=postgresql+asyncpg://postgres@127.0.0.1:15433/surgisim_test`.
- **Command:** `pytest tests/test_phase11_postgresql.py -v`
- **Result:** **1 passed in 2.05s** (exit code `0`; ran Alembic `0001_initial_schema` + `0002_system_events` including PostgreSQL `system_events` append-only triggers).

## 4. Frontend Lint, Unit Tests, and Production Build
- **Lint (`npm run lint`):** `eslint src --ext .js,.jsx` -> **0 errors**.
- **Unit Tests (`npm run test`):** `vitest run` (`src/tests/phase13_workstation.test.jsx`) -> **Test Files 1 passed (1), Tests 10 passed (10)** (`335ms` test execution; sandbox logged a non-fatal `EPERM` on parent `C:\Users\Meenal Sinha\Downloads\package.json`).
- **Build (`npm run build`):** `vite build` -> **PASS** (`684 modules transformed`, `dist/index.html 0.74 kB`, built in `10.48s`).

## 5. Native C / QNX CMake Debug & Release
- **Debug (`run_cmake_tests.bat`):** `4/4` portable host suites PASS (`test_foundation`, `test_protocol`, `test_safety_and_telemetry`, `test_gateway_bridge`), `test_qnx_ipc` `***Skipped` (non-QNX host; `0.20s`, exit code `0`).
- **Release (`run_cmake_tests.bat`):** `4/4` portable host suites PASS, `test_qnx_ipc` `***Skipped` (`0.20s`, exit code `0`).
- **Native QNX / QEMU:** **BLOCKED** (QNX SDP 8.0 and QEMU target image not installed on this Windows host).
