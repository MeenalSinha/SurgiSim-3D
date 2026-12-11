# Phase 15 Test Evidence

- **Backend Integration + Unit (`pytest -q`):** `132 passed, 1 skipped` (only `test_phase11_postgresql.py` skipped when `TEST_POSTGRES_URL` is unset).
- **Live PostgreSQL 17.9 (`test_phase11_postgresql.py`):** `1 passed in 3.03s`.
- **Playwright Browser E2E (`npx playwright test --reporter=list`):** `6 passed (10.4s)` (`auth`, `sessions`, `simulation`, `qnx-safety`, `audit`, `failure-states`).
- **Frontend ESLint (`npm run lint`):** `0 errors`.
- **Frontend Vitest (`npm run test`):** `11 passed (1 file)`.
- **Frontend Production Build (`npm run build`):** `684 modules transformed`.
- **CMake/CTest Debug & Release:** `4 passed, 1 skipped` (`test_qnx_ipc` skipped exit 77) in both Debug and Release.
