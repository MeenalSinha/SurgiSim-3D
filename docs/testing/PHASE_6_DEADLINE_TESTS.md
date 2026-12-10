# Phase 6 Real-Time Scheduling & Deadline Test Evidence

- **Host Debug & Release (`/W4 /WX`, `-DNDEBUG` active assertions):**
  - `surgisim_rt_apply_scheduling(20, &sched)`: **VERIFIED** returns `SURGISIM_ERR_NOT_READY` (`rt_active = false`) on non-QNX host (no fake RT).
  - `surgisim_safety_engine_evaluate(..., 10000000ULL, &dec1)`: **PASS** — controlled 10 ms delay exceeding 5 ms deadline forces `outcome == SURGISIM_DECISION_BLOCK` (`DEADLINE_EXCEEDED_FAIL_CLOSED`).
  - `surgisim_deadline_tracker_record()`: **PASS** — consecutive misses (`2`) trip `miss_threshold_exceeded = true`.
- **QNX `SCHED_FIFO` Verification & QEMU Load Tests:** **BLOCKED** (QNX SDP 8.0 & QEMU not installed).
