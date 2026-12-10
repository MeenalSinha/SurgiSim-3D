# Watchdog and Fault Management (Phase 7) — SurgiSim-RT

**Date:** 2026-12-10  
**Components:** `qnx/include/surgisim/monitor/watchdog.h`, `qnx/src/monitor/watchdog.c`, `qnx/apps/qnx_monitor/main.c`

---

## 1. Independent Watchdog Architecture
- `qnx_monitor` runs independently of `qnx_supervisor` and uses QNX `timer_create(CLOCK_MONOTONIC, &ev, &tid)` with `SIGEV_PULSE_INIT` and `MsgReceivePulse()` (`#ifdef __QNX__`) — zero busy-wait polling.
- Health queries to `qnx_supervisor` are bounded by `TimerTimeout(CLOCK_MONOTONIC, _NTO_TIMEOUT_SEND | _NTO_TIMEOUT_REPLY, ...)` (`cfg.ipc_timeout_ms`).

## 2. Fault-State Machine & Latching
- States: `INITIALIZING`, `HEALTHY`, `DEGRADED`, `FAULT_DETECTED`, `FAULT_LATCHED`, `RECOVERY_PENDING`.
- Stale/duplicate heartbeat sequences (`seq <= last_seq`) and backward timestamps are rejected (`SURGISIM_ERR_PROTOCOL_INVALID`).
- Reaching `missed_heartbeat_threshold` transitions to `FAULT_LATCHED` (`surgisim_watchdog_allows_operation() == false`).
- **No Auto-Clear:** A single valid heartbeat **cannot** clear `FAULT_LATCHED`; recovery requires explicit `surgisim_watchdog_begin_recovery()` -> `N` consecutive passing `surgisim_watchdog_complete_recovery_check()` calls.
- On `qnx_supervisor`, `fault_inhibited = true` forces all evaluations to `BLOCK` (`FAULT_LATCHED_INHIBIT`).
