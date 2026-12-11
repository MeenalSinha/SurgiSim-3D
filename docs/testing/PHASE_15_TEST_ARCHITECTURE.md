# Phase 15 Test Architecture

**Project:** SurgiSim-RT  
**Scope:** End-to-end verification architecture across Python FastAPI, SQLAlchemy/SQLite/PostgreSQL, React/Three.js, and QNX boundary contracts.  
**Important Scope Note:** Live QNX SDP 8.0 native execution (`qcc`, `mkqnximage`, `qemu-system-x86_64`) is **BLOCKED** on this Windows 11 host because the QNX toolchain and QEMU are not installed. All QNX bridge integration and browser E2E tests use an explicitly labeled `QNX_TEST_DOUBLE` TCP/SRT1/HMAC server and never claim native QNX execution.

## 1. Test Pyramid & Isolation

| Tier | Location | Runner | Isolation Boundary |
|---|---|---|---|
| Unit (C11) | `qnx/tests/unit/` | CTest (Debug & Release) | Static `surgisim_common` library; `test_qnx_ipc` skipped (`exit 77`) on non-QNX host |
| Unit (Python) | `backend/tests/test_*.py` | `pytest` | Temp SQLite DBs (`tmp_path`) or explicit `TEST_POSTGRES_URL` |
| Unit (Frontend) | `frontend/src/tests/` | Vitest + Testing Library | jsdom + mocked Axios boundary (`e2e/` excluded) |
| Backend Integration | `backend/tests/integration/` | `pytest tests/integration` | Full FastAPI lifespan, Alembic migrations, SQLite WAL + FK triggers, `QnxTestDoubleServer` (`QNX_TEST_DOUBLE`) |
| Browser E2E | `frontend/e2e/*.spec.js` | Playwright Chromium 160 | Disposable temp SQLite (`run_e2e_backend.py` on `:18123`), Vite dev server (`:15174`), `QNX_TEST_DOUBLE` |
| Live PostgreSQL | `backend/tests/test_phase11_postgresql.py` | `pytest` | Ephemeral PostgreSQL 17.9 instance (`TEST_POSTGRES_URL`) |

## 2. Fail-Closed Verification Invariants

1. `QNX BLOCK` always yields `BLOCKED` and `can_proceed = false`, overriding analytical `APPROVED`.
2. Missing, unreachable, timed-out, HMAC-tampered, or policy-mismatched QNX responses produce `FAIL_CLOSED` and `can_proceed = false`.
3. Cross-user session/audit/report access returns `403` or `404` without leaking data.
4. `audit_events` and `system_events` remain append-only under SQLite and PostgreSQL triggers.
