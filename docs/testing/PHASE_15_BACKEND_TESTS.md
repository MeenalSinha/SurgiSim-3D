# Phase 15 Backend Integration Tests

**Directory:** [backend/tests/integration/](file:///c:/Users/Meenal%20Sinha/Downloads/SurgiSim-3D/backend/tests/integration/)  
**Harness:** [conftest.py](file:///c:/Users/Meenal%20Sinha/Downloads/SurgiSim-3D/backend/tests/integration/conftest.py) (`QnxTestDoubleServer`, explicitly marked `QNX_TEST_DOUBLE`)

## Test Modules

| File | Coverage |
|---|---|
| [test_full_simulation_workflow.py](file:///c:/Users/Meenal%20Sinha/Downloads/SurgiSim-3D/backend/tests/integration/test_full_simulation_workflow.py) | Login -> patient/session creation -> safe & blocked `/v1/simulate` -> DB persistence -> audit & report verification |
| [test_qnx_bridge_integration.py](file:///c:/Users/Meenal%20Sinha/Downloads/SurgiSim-3D/backend/tests/integration/test_qnx_bridge_integration.py) | Real TCP SRT1 framing, HMAC-SHA256 verification, replay sequence tracking, health queries via `QnxTestDoubleServer` |
| [test_fail_closed_integration.py](file:///c:/Users/Meenal%20Sinha/Downloads/SurgiSim-3D/backend/tests/integration/test_fail_closed_integration.py) | QNX unavailable, invalid HMAC, policy SHA-256 mismatch, and `QNX BLOCK` overriding analytical approval |
| [test_database_atomicity.py](file:///c:/Users/Meenal%20Sinha/Downloads/SurgiSim-3D/backend/tests/integration/test_database_atomicity.py) | SQLite WAL + FK enforcement, append-only `audit_events` trigger enforcement, transaction rollback atomicity |
| [test_security_integration.py](file:///c:/Users/Meenal%20Sinha/Downloads/SurgiSim-3D/backend/tests/integration/test_security_integration.py) | Missing/expired/invalid JWT, role enforcement, cross-user session/report isolation, last-admin protection |
| [test_restart_recovery.py](file:///c:/Users/Meenal%20Sinha/Downloads/SurgiSim-3D/backend/tests/integration/test_restart_recovery.py) | High-water-mark sequence seeding from SQLite across FastAPI app restarts preventing stale sequence replay |
| [test_audit_reconstruction.py](file:///c:/Users/Meenal%20Sinha/Downloads/SurgiSim-3D/backend/tests/integration/test_audit_reconstruction.py) | End-to-end correlation ID matching between `audit_events`, `system_events`, `qnx_decisions`, and `/v1/report` |

## Latest Execution

- `pytest -q` (full backend suite including `backend/tests/integration/`): **132 passed, 1 skipped** (`test_phase11_postgresql.py` skipped when `TEST_POSTGRES_URL` is unset).
- `test_phase11_postgresql.py` against live PostgreSQL `17.9`: **1 passed**.
