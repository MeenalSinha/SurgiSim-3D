# Failure Scenario Matrix (Phase 16)

| # | Scenario | Expected Fail-Closed Behavior | Verified Status |
|---|---|---|---|
| 1 | Supervisor crash | `BLOCKED` / `can_proceed=false`, audit logged | **PASS** (`QNX_TEST_DOUBLE`) |
| 2 | Gateway crash / TCP disconnect | `BLOCKED` / `FAIL_CLOSED`, recovers on restart | **PASS** (`QNX_TEST_DOUBLE`) |
| 3 | Watchdog fault latch | C11 engine & arbitrator reject approvals | **PASS** (C11 + Python) |
| 4 | Deadline violation | `DEADLINE_EXCEEDED_FAIL_CLOSED` -> `BLOCKED` | **PASS** |
| 5 | Corrupted SRT1 / HMAC failure | Frame rejected, `FAIL_CLOSED` | **PASS** |
| 6 | Policy SHA-256 / version mismatch | `FAIL_CLOSED` until policy matches | **PASS** |
| 7 | Replay / duplicate `request_id` | Rejected by `ReplayCache` | **PASS** |
| 8 | Stale response timestamp | Rejected even with valid HMAC | **PASS** |
| 9 | Delayed response > timeout | Bridge timeout -> `FAIL_CLOSED` | **PASS** |
| 10 | Mid-frame network disconnect | Partial frame discarded -> `FAIL_CLOSED` | **PASS** |
| 11 | Database outage | `503`, no false approval, recovers cleanly | **PASS** |
| 12 | Backend mid-tx crash | Transaction rolled back cleanly | **PASS** |
| 13 | Frontend disconnect | Persisted audit/report reconstructible | **PASS** |
| 14 | Invalid configuration | Startup / evaluation fails closed | **PASS** |
| 15 | Native QNX IPC failure | Honest `NOT_READY` on host; QEMU live **BLOCKED** | **PASS (Host) / BLOCKED (QNX)** |
