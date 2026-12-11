# Phase 15 Consolidated Test Results

| Suite | Command | Outcome | Notes |
|---|---|---|---|
| Backend Full Pytest | `pytest -q` (in `backend/`) | **132 passed, 1 skipped** | `test_phase11_postgresql.py` skipped without `TEST_POSTGRES_URL` |
| Live PostgreSQL 17.9 | `pytest tests/test_phase11_postgresql.py -v` | **1 passed** | Ephemeral PG 17.9 instance (`pg17_p1517_data`) |
| Frontend ESLint | `npm run lint` (in `frontend/`) | **PASS (0 errors)** | Clean JS/JSX lint |
| Frontend Vitest | `npm run test` (in `frontend/`) | **11 passed (1 file)** | `e2e/` excluded in `vitest.config.js` |
| Frontend Vite Build | `npm run build` (in `frontend/`) | **PASS** | 684 modules transformed |
| Playwright E2E | `npx playwright test --reporter=list` | **6 passed (10.4s)** | Isolated `:18123` + `:15174` + `QNX_TEST_DOUBLE` |
| QNX CMake/CTest (Debug) | `ctest --test-dir qnx/build-debug` | **4 passed, 1 skipped** | `test_qnx_ipc` skipped (`exit 77`) on Windows |
| QNX CMake/CTest (Release) | `ctest --test-dir qnx/build-release` | **4 passed, 1 skipped** | `test_qnx_ipc` skipped (`exit 77`) on Windows |
| Native QNX / QEMU Integration | N/A | **BLOCKED** | QNX SDP 8.0 (`qcc`) and QEMU not installed |
