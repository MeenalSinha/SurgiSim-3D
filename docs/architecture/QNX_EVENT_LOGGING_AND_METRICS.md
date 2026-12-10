# QNX Event Logging and Metrics (Phase 8) — SurgiSim-RT

**Date:** 2026-12-10  
**Components:** `qnx/include/surgisim/telemetry/telemetry.h`, `qnx/src/telemetry/telemetry.c`, `qnx/include/surgisim/protocol/ipc_messages.h`

---

## 1. Structured Event Schema & Ring Buffer
- Centralized `surgisim_event_t` (`schema_version = 1`, `event_seq`, `event_type`, `severity`, `process_name`, `timestamp_ns`, `correlation_id`, `reason_code`, `rule_id`, `policy_version`, `duration_ns`). Zero patient PII/PHI.
- Fixed-capacity `surgisim_event_ring_t` (`capacity <= SURGISIM_EVENT_RING_MAX = 256`, zero dynamic allocation in hot path).
- **Overflow Policy:** Drops oldest entry on full buffer and increments `events_dropped`, `overflow_count`, and `critical_events_dropped` (when a `CRITICAL` event is overwritten) so loss is always observable.

## 2. Latency Histograms & Metrics Query Interface
- `surgisim_latency_hist_t`: Configurable ascending bucket boundaries (`upper_bounds_ns[]` + overflow bucket), `sample_count`, `min_ns`, `max_ns`, `sum_ns`, `deadline_misses`.
- `surgisim_metrics_snapshot_t`: Reconciles `total_requests == allow_count + flag_count + block_count + rejected_count`.
- Protocol v2 (`SURGISIM_IPC_PROTO_VERSION = 2`) adds bounded `METRICS_REQUEST`/`METRICS_RESPONSE` and `EVENTS_REQUEST`/`EVENTS_RESPONSE` (max `4` events per IPC message).
