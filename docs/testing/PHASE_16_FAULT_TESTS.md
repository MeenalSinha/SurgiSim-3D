# Phase 16 Fault Injection Tests

**Location:** [tests/fault_injection/](file:///c:/Users/Meenal%20Sinha/Downloads/SurgiSim-3D/tests/fault_injection/)  
**Execution:** `pytest tests/fault_injection/scenarios -v`  
**Result:** **15 passed, 14 warnings in 5.33s**

All 15 failure scenarios defined in [FAILURE_MODES_AND_RECOVERY.md](file:///c:/Users/Meenal%20Sinha/Downloads/SurgiSim-3D/docs/architecture/FAILURE_MODES_AND_RECOVERY.md) are implemented as automated, reproducible tests in isolated temp directories (`tmp_path`) and loopback ports:

1. `test_supervisor_crash.py` — Supervisor crash fails closed (`BLOCKED` / `can_proceed=false`) and recovers on health restoration.
2. `test_gateway_crash.py` — Gateway TCP disconnect fails closed and recovers after restart.
3. `test_watchdog_timeout.py` — Watchdog fault latch in C11 `surgisim_safety_engine` & arbitrator fail-closed behavior.
4. `test_deadline_violation.py` — Deadline violation in C11 engine and Python bridge produces fail-closed block.
5. `test_corrupted_message.py` — Corrupted SRT1 magic bytes and tampered HMAC-SHA256 rejected.
6. `test_policy_mismatch.py` — Policy SHA-256 and version mismatch fail closed until aligned.
7. `test_replay.py` — Duplicate `request_id` and stale `sequence_num` rejected.
8. `test_stale_response.py` — Stale timestamp response with valid HMAC rejected.
9. `test_delayed_response.py` — Response exceeding configured timeout fails closed.
10. `test_network_disconnect.py` — Mid-frame TCP EOF fails closed and recovers cleanly.
11. `test_database_outage.py` — Database outage returns `503` without false approval and recovers.
12. `test_backend_crash.py` — Mid-transaction failure rolls back cleanly without orphan audit/action records.
13. `test_frontend_disconnect.py` — Client disconnect recovery reconstructs persisted audit and report records.
14. `test_invalid_configuration.py` — Missing/invalid compliance or QNX configuration fails closed.
15. `test_native_ipc_failure.py` — Native IPC unavailability returns honest `NOT_READY` on host; live QNX native fault injection remains `BLOCKED`.
