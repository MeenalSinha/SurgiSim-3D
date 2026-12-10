# Phases 0–8 Configuration Audit — SurgiSim-RT

**Project:** SurgiSim-RT  
**Date:** 2026-12-10  
**Scope:** Native QNX Subsystem (`qnx/` Phases 2–8) + Baseline Python/Frontend Configuration Inventory Verification (`backend/`, `frontend/` Phase 0).

---

## 1. Native QNX Subsystem (`qnx/`) — Zero Hardcoded Operational Config

All operational configuration parameters in the QNX C11 subsystem are externalized into validated JSON configuration files (`qnx/config/qnx_runtime.example.json` and `qnx/config/safety_policy.example.json`) loaded via `--config <path>` / `SURGISIM_QNX_CONFIG` with strict schema, range, and path-traversal validation (`..` rejected, duplicate keys rejected, NUL/trailing tokens rejected):

| Domain | Parameters Externalized & Validated | Source Module |
|---|---|---|
| **Deployment & IPC** | `environment`, `target_arch`, `supervisor_service_name`, `gateway_service_name`, `monitor_service_name`, `policy_bundle_path`, `log_level`, `max_message_bytes`, `ipc_timeout_ms`, `allow_ipc_shutdown` | [runtime_config.c](../../qnx/src/config/runtime_config.c) |
| **RT Scheduling & Deadlines** | `supervisor_priority`, `gateway_priority`, `monitor_priority`, `decision_deadline_ns`, `consecutive_miss_threshold` | [runtime_config.c](../../qnx/src/config/runtime_config.c) |
| **Watchdog & Supervision** | `watchdog_interval_ms`, `missed_heartbeat_threshold`, `recovery_required_checks`, `monitor_supervision_required` | [runtime_config.c](../../qnx/src/config/runtime_config.c) |
| **Telemetry & Histograms** | `event_ring_capacity`, `histogram_bucket_count`, `histogram_buckets_ns[1..16]` (strictly ascending `> 0`) | [runtime_config.c](../../qnx/src/config/runtime_config.c) |
| **Deterministic Safety Policy** | `schema_version`, `policy_id`, `policy_version` (strict SemVer digits), `unmatched_outcome` (`!= ALLOW`), `organs[]` (`organ_id`, `coordinate_frame`, `units`, `bounds`), `zones[]` (`zone_id`, `type`, `criticality`, coordinates, radii), `rules[]` (`rule_id`, `priority`, `condition`, `outcome`, `threshold`, `reason_code`, `guideline_ref`), canonical SHA-256 | [policy_config.c](../../qnx/src/config/policy_config.c) |

- **Verified:** Zero hardcoded thresholds, service names, priorities, deadlines, ring capacities, histogram boundaries, or anatomical dimensions remain in `qnx_supervisor/main.c`, `qnx_gateway/main.c`, `qnx_monitor/main.c`, `safety_engine.c`, `scheduler.c`, `watchdog.c`, or `telemetry.c`.

---

## 2. Host Baseline (`backend/`, `frontend/`) — Phase 0 Configuration Debt (Deferred to Phases 10–13 & 18)

The 22 hardcoded settings documented in [CONFIGURATION_AUDIT.md](CONFIGURATION_AUDIT.md) (e.g., `JWT_SECRET` dev fallback in `backend/core/security.py`, fallback `admin`/`surgisim_admin` seeding in `backend/core/seeding.py` and auto-login in `frontend/src/App.jsx`, rate limiter defaults in `backend/middleware/rate_limit.py`, and unused `risk_models.json` weights) were confirmed unchanged and remain scheduled for remediation in Phases 10–13 and 18 per [IMPLEMENTATION_ROADMAP.md](../roadmap/IMPLEMENTATION_ROADMAP.md).
