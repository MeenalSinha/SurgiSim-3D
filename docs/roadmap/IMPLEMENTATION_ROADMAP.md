# Implementation Roadmap (Phases 2–20) — SurgiSim-RT

**Project:** SurgiSim-RT  
**Date:** 2026-12-10  
**Status Note:** Phases 0 and 1 are complete. Phases 2–8 C11 source, CMake/Makefile automation, and host-portable unit/integration suites are host-verified (`MSVC 19.50.35728.0` `/std:c11 /W4 /WX`, `4/4` Debug & Release PASS), while QNX `qcc` compilation and QEMU runtime execution remain **BLOCKED** pending QNX SDP 8.0 and QEMU installation. Phases 9–14 (FastAPI–QNX TCP/HMAC bridge & arbitrator, 7-agent refactoring & `BaseSettings`, SQLAlchemy 2.x + Alembic `0001`–`0003` + append-only `audit_events`/`system_events`, RBAC & explicit bootstrap, `1:1` 3D frontend + Vitest/ESLint, correlation reconstruction, nullable QNX telemetry, durable `/v1/report`, deep `/v1/health` + `/v1/health/live`) are implemented and verified (`125 passed, 0 failed, 1 skipped` across full `pytest -q`, live PostgreSQL `17.9` `1 passed`, frontend ESLint `0` errors / Vitest `11/11` / Vite build PASS). Phases 15–20 remain pending.

---

## Critical Path
`Phase 2 (QNX Env)` -> `Phase 3 (QNX Foundation)` -> `Phase 4 (Native IPC)` -> `Phase 5 (Safety Supervisor)` -> `Phase 6 (RT Scheduling/Deadlines)` -> `Phase 7 (Watchdog)` -> `Phase 9 (FastAPI-QNX Bridge)` -> `Phase 15 (Integration Testing)` -> `Phase 16 (Fault Injection)` -> `Phase 17 (Benchmarking)` -> `Phase 19 (Audit/Release)` -> `Phase 20 (Submission)`.

**Parallelizable Streams (after Phase 1):**
- `Phase 10 (7-Agent Refactor)` + `Phase 11 (DB/Session)` + `Phase 12 (Security/Auth)` can progress in parallel with `Phases 2–8` on the host side, converging at `Phase 9`.
- `Phase 13 (Frontend Upgrade)` can start once API contracts in `Phase 9/10` are frozen.

---

## Phase Definitions (Phases 2–20)

| Phase | Objective | Key Dependencies | Expected Components / Deliverables | Verification & Completion Gate |
|---|---|---|---|---|
| **Phase 2 — QNX 8.0 Dev Environment** | Install/verify QNX SDP 8.0, `qcc`/`q++`, `mkqnximage`, QEMU x86_64 bootable IFS | Host license & QEMU | `qnx/Makefile`, bootable QEMU x86_64 script | `qcc --version` succeeds; QEMU boots QNX 8.0 shell. |
| **Phase 3 — QNX Native App Foundation** | Create C/C++ project skeleton, config loader, policy JSON parser, logging macros | Phase 2 | `qnx/src/common/`, `qnx/src/config/` | Compiles cleanly with `-Wall -Wextra -Werror` on `qcc`. |
| **Phase 4 — Native IPC & Process Architecture** | Implement `qnx_supervisor`, `qnx_gateway`, `qnx_monitor` channels & `MsgSend`/`MsgReceive`/`MsgReply` | Phase 3 | `qnx_supervisor`, `qnx_gateway`, `qnx_monitor` IPC layer | IPC round-trip unit test passes on QEMU. |
| **Phase 5 — Deterministic Safety Supervisor** | Implement deterministic rule engine (`ALLOW`/`FLAG`/`BLOCK`), coordinate bounds, policy SHA-256 | Phase 4 | `qnx/src/supervisor/` | Deterministic rule tests match host policy spec 100%. |
| **Phase 6 — RT Scheduling & Deadline Management** | Configure `SCHED_FIFO` priorities and `CLOCK_MONOTONIC` per-decision deadline checks | Phase 5 | `sched_setscheduler`, deadline timer logic | Deadline miss detection verified under load on QEMU. |
| **Phase 7 — Watchdog & Fault Management** | Implement `qnx_monitor` `timer_create(CLOCK_MONOTONIC, SIGEV_PULSE)` watchdog & fault latching | Phase 6 | `qnx/src/monitor/` | `SIGSTOP` on `qnx_supervisor` trips watchdog fault. |
| **Phase 8 — QNX Event Logging & Metrics** | Structured QNX event ring/stream, latency histograms, health metrics endpoint | Phase 7 | `qnx/src/telemetry/` | Structured events & ns timings exported cleanly. |
| **Phase 9 — FastAPI–QNX Communication Bridge** | Implement `QnxBridgeClient` (TCP/HMAC framing) + `DecisionArbitrator` (fail-closed) | Phase 4–8 | `backend/qnx_bridge/`, `backend/core/arbitrator.py` | Arbitration matrix unit tests + live QEMU bridge test pass. |
| **Phase 10 — 7-Agent Pipeline Refactoring** | Fix Phase 0 defects: `BaseSettings`, load `risk_models.json`, `NaN` guard, `ExplainabilityAgent` schema, fail-closed compliance | Phase 1 | `backend/agents/*.py`, `backend/core/config.py` | All `test_all.py` async & schema tests pass. |
| **Phase 11 — Database & Session Architecture** | Normalized SQLAlchemy/Alembic schema (PostgreSQL + SQLite WAL), append-only `audit_events`, session ownership | Phase 10 | `backend/db/`, `alembic/` | Migration up/down, concurrency, and append-only tests pass. |
| **Phase 12 — Security & Access Control** | Remove hardcoded admin/JWT fallback, RBAC, login rate limit, session ownership enforcement | Phase 10, 11 | `backend/api/auth.py`, `backend/middleware/` | Unauthenticated/cross-user/tampered-IPC tests all rejected. |
| **Phase 13 — Frontend & 3D Visualization Upgrade** | Interactive login, session/organ selector, `OrganViewer` radius parity, QNX status/fail-closed banner, fix `ExplanationPanel` | Phase 9, 10, 12 | `frontend/src/**` | `vitest` + `eslint` + `npm run build` pass. |
| **Phase 14 — Auditability & Observability** | End-to-end correlation IDs, QNX telemetry in audit/reports, `/v1/health` deep check | Phase 9, 11, 13 | Audit UI, `/v1/health`, `/v1/report` | Full action-to-QNX-to-DB reconstruction verified. |
| **Phase 15 — Comprehensive Testing** | Fix/expand `test_api.py`, E2E Playwright/pytest tests against live QEMU QNX | Phase 9–14 | `backend/tests/`, `frontend/tests/` | All suites pass with explicit tier labels. |
| **Phase 16 — Fault Injection & Reliability Testing** | Execute all 15 failure-mode tests (crashes, timeouts, HMAC tamper, policy mismatch) | Phase 15 | Fault injection suite & report | 100% of fault scenarios fail closed & recover cleanly. |
| **Phase 17 — Performance Benchmarking** | Measure actual QNX IPC, supervisor latency, jitter, throughput, memory on QEMU/QNX | Phase 15 | Benchmark suite & `BENCHMARK_REPORT.md` | Replace all `TBD` NFRs with measured empirical data. |
| **Phase 18 — Deployment & CI/CD** | Fix `docker-compose.yml` healthcheck, GitHub Actions CI, QEMU launch automation | Phase 15 | `docker-compose.yml`, `.github/workflows/` | Reproducible container + CI checks green. |
| **Phase 19 — Documentation, Security Audit & Release** | Final security scan, update `README.md`/`API.md`, verify no Phase 0 debt remains | Phase 16–18 | Release checklist & final audit | Zero open CRITICAL/HIGH findings. |
| **Phase 15 — Comprehensive Testing** | Integration tests (`backend/tests/integration/`), Playwright E2E (`frontend/e2e/`), CMake/CTest Debug & Release, live PostgreSQL 17.9 | Phase 14 | **PASS (Host / PG 17 / Browser / C11)**; **BLOCKED (Native QNX / QEMU)** | [PHASE_15_COMPLETION_REPORT.md](file:///c:/Users/Meenal%20Sinha/Downloads/SurgiSim-3D/docs/phase-reports/PHASE_15_COMPLETION_REPORT.md) |
| **Phase 16 — Fault Injection & Reliability** | 15 automated failure/recovery scenarios (`tests/fault_injection/scenarios/`) | Phase 15 | **PASS (15/15 Host)**; **BLOCKED (Native QNX / QEMU)** | [PHASE_16_COMPLETION_REPORT.md](file:///c:/Users/Meenal%20Sinha/Downloads/SurgiSim-3D/docs/phase-reports/PHASE_16_COMPLETION_REPORT.md) |
| **Phase 17 — Performance Benchmarking** | Host C11 `safety_engine`, TCP/SRT1/HMAC bridge, E2E `/v1/simulate`, concurrency=4 benchmarks (`benchmarks/`) | Phase 16 | **PASS (Host Preliminary, 0 errors)**; **BLOCKED (Native QNX / QEMU)** | [PHASE_17_COMPLETION_REPORT.md](file:///c:/Users/Meenal%20Sinha/Downloads/SurgiSim-3D/docs/phase-reports/PHASE_17_COMPLETION_REPORT.md) |
| **Phase 18 — Deployment & CI/CD** | Docker Compose (`postgres:17.2-alpine`, `migrate`, `backend`, `frontend`), QEMU scripts, 5 GitHub Actions workflows | Phase 17 | **PASS (`docker compose config -q`)**; **BLOCKED (Docker daemon offline / Native QNX CI)** | [PHASE_18_TO_20_FINAL_AUDIT.md](file:///c:/Users/Meenal%20Sinha/Downloads/SurgiSim-3D/docs/audits/PHASE_18_TO_20_FINAL_AUDIT.md) |
| **Phase 19 — Docs, Security Audit & Release** | `/v1/` API docs, `v2.2.0` alignment, `npm audit` (0 vulns), `pip_audit` analysis, CycloneDX SBOMs | Phase 18 | **PASS (Host RC)**; **PENDING (Root `LICENSE`, Native QNX)** | [RELEASE_VERIFICATION.md](file:///c:/Users/Meenal%20Sinha/Downloads/SurgiSim-3D/docs/release/RELEASE_VERIFICATION.md) |
| **Phase 20 — QNX Hackathon Submission** | Complete `submission/` package, 5 Mermaid diagrams, UI screenshots, storyboard, 14-slide outline | Phase 19 | **CONTENT READY**; **BLOCKED (Live QNX Demo)** | [SUBMISSION_CHECKLIST.md](file:///c:/Users/Meenal%20Sinha/Downloads/SurgiSim-3D/submission/SUBMISSION_CHECKLIST.md) |
