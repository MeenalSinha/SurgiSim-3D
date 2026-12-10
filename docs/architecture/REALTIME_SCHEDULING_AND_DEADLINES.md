# Real-Time Scheduling and Deadlines (Phase 6) — SurgiSim-RT

**Date:** 2026-12-10  
**Components:** `qnx/include/surgisim/rt/scheduler.h`, `qnx/src/rt/scheduler.c`

---

## 1. Scheduling Architecture & Priorities
- Configured externally via `qnx_runtime.example.json`: `monitor_priority > supervisor_priority > gateway_priority > 0`.
- `qnx_supervisor` and `qnx_monitor` call `surgisim_rt_apply_scheduling()` on `#ifdef __QNX__`:
  - Validates priority against `sched_get_priority_min(SCHED_FIFO)` and `sched_get_priority_max(SCHED_FIFO)`.
  - Applies `sched_setscheduler(0, SCHED_FIFO, &param)` and reads back `sched_getscheduler(0)` and `sched_getparam(0, &verify)` to confirm effective priority.
  - Never silently falls back to ordinary scheduling as "RT active"; non-QNX host returns `SURGISIM_ERR_NOT_READY` (`rt_active = false`).

## 2. Monotonic Timing & Deadline Enforcement
- Uses `clock_gettime(CLOCK_MONOTONIC, ...)` on POSIX/QNX (and overflow-safe quotient-remainder QPC on Windows host).
- `surgisim_safety_engine_evaluate()` measures `eval_duration_ns = (t_end - t_start) + simulated_delay_ns` (test-only delay parameter, `0` in production).
- **Fail-Closed Deadline Invariant:** If `eval_duration_ns > decision_deadline_ns`, `outcome` is forced to `BLOCK` (`DEADLINE_EXCEEDED_FAIL_CLOSED`) regardless of anatomical safety.
- `surgisim_deadline_tracker_t` tracks total evaluations, deadline misses, consecutive misses, and latches `miss_threshold_exceeded` -> `fault_inhibited = true`.
