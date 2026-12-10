# Phase 1 Architecture Summary Report — SurgiSim-RT

**Project:** SurgiSim-RT  
**Date:** 2026-12-10  
**Status:** Complete (Repaired/Verified during Pre-Flight)

---

## 1. Completed Product Requirements
- Defined vision, scope, non-goals, and medical/safety boundaries in [PRODUCT_REQUIREMENTS.md](../requirements/PRODUCT_REQUIREMENTS.md) (synthetic data only; research prototype).
- Specified Workflows A–D in [USE_CASES.md](../requirements/USE_CASES.md).
- Assigned 12 Functional Requirements (`FR-001`–`FR-012`) in [FUNCTIONAL_REQUIREMENTS.md](../requirements/FUNCTIONAL_REQUIREMENTS.md) and 12 Non-Functional Requirements (`NFR-001`–`NFR-012`) in [NON_FUNCTIONAL_REQUIREMENTS.md](../requirements/NON_FUNCTIONAL_REQUIREMENTS.md), traced via [REQUIREMENT_TRACEABILITY_MATRIX.md](../requirements/REQUIREMENT_TRACEABILITY_MATRIX.md).

## 2. Architecture Decisions (ADRs)
All 10 ADRs (`ADR-001`–`ADR-010`) under `docs/architecture/decisions/` are consistent with the target architecture:
- Retain React 18 + Vite + R3F (`ADR-001`) and FastAPI (`ADR-002`) while fixing Phase 0 security/contract defects in Phases 10–13.
- Isolate QNX 8.0 safety supervision in a 3-process native model (`ADR-003`) using QNX `name_attach`/`name_open` + `MsgSend`/`MsgReceive`/`MsgReply` (`ADR-004`).
- Use length-prefixed TCP + HMAC-SHA256 (`SRT1`) between Host and QNX (`ADR-005`), fail-closed arbitration (`ADR-006`), PostgreSQL 16 + SQLite WAL (`ADR-007`), Pydantic `BaseSettings` (`ADR-008`), correlated structured logging (`ADR-009`), and dual-tier CI/CD (`ADR-010`).

## 3. QNX Runtime & IPC Design
- **Processes:** `qnx_supervisor` (`SCHED_FIFO`, high RT priority), `qnx_gateway` (medium priority, host-socket isolation), `qnx_monitor` (monitor priority, watchdog/deadline/telemetry).
- **Native IPC:** Verified QNX SDP 8.0 `name_attach()` / `name_open()` for service discovery, `MsgSend()` / `MsgReceive()` / `MsgReply()` for synchronous IPC, `TimerTimeout(..., _NTO_TIMEOUT_SEND | _NTO_TIMEOUT_REPLY, ...)` for bounded blocking IPC, and `timer_create(CLOCK_MONOTONIC, SIGEV_PULSE)` for periodic timers.

## 4. Arbitration, Security, Configuration & Testing
- **Arbitration:** QNX `BLOCK` and any QNX unavailability/timeout/invalid response force `BLOCKED` / `FAIL_CLOSED` ([DECISION_ARBITRATION.md](../architecture/DECISION_ARBITRATION.md)).
- **Security:** Eliminates hardcoded admin/JWT fallbacks, enforces RBAC & session ownership, protects IPC with HMAC-SHA256 + replay cache, and enforces append-only audit ([THREAT_MODEL.md](../security/THREAT_MODEL.md)).
- **Configuration & Testing:** Zero hardcoded operational config ([CONFIGURATION_SPECIFICATION.md](../operations/CONFIGURATION_SPECIFICATION.md)); test pyramid separating host-portable, QNX cross-compile, QEMU, and fault-injection tiers ([TEST_STRATEGY.md](../testing/TEST_STRATEGY.md)).

## 5. Outstanding Open Decisions
1. **Host-to-QNX mTLS (`ADR-005`):** Currently `OPEN` for Phase 9/12 (TCP + HMAC-SHA256 selected for v1; mTLS optional if deployed across untrusted networks).
2. **Numeric Performance Targets (`NFR-004`–`NFR-007`):** Marked `TBD — TO BE ESTABLISHED THROUGH PHASE-SPECIFIC BENCHMARKING` until Phase 17 on QEMU/QNX.
