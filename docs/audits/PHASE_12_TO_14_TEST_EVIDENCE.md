# Phase 12 to 14 Test Evidence

All results below were directly executed and observed after the final edits.

## 1. Backend Scoped Suite (Phases 1–14)
- **Command:** `pytest tests/test_all.py tests/test_phase9_bridge_and_arbitration.py tests/test_phase10_agents_and_config.py tests/test_phase11_database_and_ownership.py tests/test_phase12_security.py tests/test_phase14_observability.py tests/test_cross_phase_integration.py -q`
- **Result:** **85 passed, 113 warnings in 8.67s** (`0 failed`, `0 skipped`).

## 2. Full Backend Suite (Including Legacy `test_api.py` & Optional `test_phase11_postgresql.py`)
- **Command:** `pytest -q`
- **Result:** **21 failed, 100 passed, 1 skipped, 137 warnings in 9.57s**.
- **Breakdown:**
  - All `21 failed` are exclusively legacy `tests/test_api.py` assertions (unauthenticated requests returning `401`, legacy `"SurgiSim-3D API running"` root string, legacy `/health` & `/audit-log` 404s).
  - `1 skipped` is `tests/test_phase11_postgresql.py` when `POSTGRES_TEST_URL` is unset (verified live on PostgreSQL `17.0.9.0` during pre-upgrade audit: `1 passed in 2.98s`).

## 3. Frontend Lint, Unit Tests, and Production Build
- **Lint (`npm run lint`):** `eslint src --ext .js,.jsx` -> **0 errors**.
- **Unit Tests (`npm run test`):** `vitest run` -> **Test Files 1 passed (1), Tests 7 passed (7)** in `src/tests/phase13_workstation.test.jsx` (`237ms` test execution; sandbox logged a non-fatal `EPERM` on parent `C:\Users\Meenal Sinha\Downloads\package.json`).
- **Build (`npm run build`):** `vite build` -> **PASS** (`684 modules transformed`, `dist/index.html 0.74 kB`, built in `10.18s`).

## 4. Native C / QNX CMake Debug & Release
- **Debug (`run_cmake_tests.bat`):** `4/4` portable host suites PASS (`test_foundation`, `test_protocol`, `test_safety_and_telemetry`, `test_gateway_bridge`), `test_qnx_ipc` `***Skipped` (non-QNX host; `0.41s`).
- **Release (`run_cmake_tests.bat`):** `4/4` portable host suites PASS, `test_qnx_ipc` `***Skipped` (`0.36s`).
- **Native QNX / QEMU:** **BLOCKED** (QNX SDP 8.0 and QEMU target image not installed on this Windows host).
