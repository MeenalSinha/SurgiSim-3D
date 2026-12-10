# Phase 7 Watchdog & Fault-Management Test Evidence

- **Host Debug & Release (`/W4 /WX`, `-DNDEBUG` active assertions):**
  - `test_watchdog_state_machine()`: **PASS** — `INITIALIZING -> HEALTHY`, rejects stale/duplicate heartbeat sequence, 2 missed heartbeats -> `FAULT_DETECTED` -> `FAULT_LATCHED`, single valid heartbeat does NOT clear `FAULT_LATCHED`, `RECOVERY_PENDING` requires 2 consecutive passing checks to return to `HEALTHY`.
- **QNX `timer_create(CLOCK_MONOTONIC, SIGEV_PULSE)`, `SIGSTOP`, and Process-Kill QEMU Fault Injection:** **BLOCKED** (QNX SDP 8.0 & QEMU not installed).
