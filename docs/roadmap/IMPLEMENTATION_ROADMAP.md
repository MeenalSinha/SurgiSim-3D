# Implementation Roadmap (Phases 2–20) — SurgiSim-RT

**Project:** SurgiSim-RT (`v2.2.0`)  
**Date:** 2026-12-11  
**Overall Project Status:** **HOST-VERIFIED RELEASE CANDIDATE — NATIVE QNX VALIDATION PENDING**

**Summary by Phase Range:**
- **Phases 0–1 (Baseline & Architecture):** Complete.
- **Phases 2–8 (Native QNX C11 Subsystem):** Portable C11 core, deterministic safety engine, `SRT1`/`HMAC-SHA256`, deadline tracker, watchdog, and telemetry compile cleanly with Debug/Release warnings-as-errors (`4/4` portable CTest suites pass; `test_qnx_ipc` skipped on non-QNX host). Native `qcc` cross-compilation and QEMU execution remain **BLOCKED** pending licensed QNX SDP 8.0 installation.
- **Phases 9–14 (Bridge, 7 Agents, DB, Security, Frontend, Observability):** Complete and verified on host (`SQLite WAL` + live `PostgreSQL 17.9`).
- **Phases 15–17 (Testing, Fault Injection, Performance):** Host integration, Playwright E2E, `15/15` fault-injection scenarios (`QNX_TEST_DOUBLE`), and host preliminary benchmarks complete (`0` errors). Native QNX execution and benchmarks (`NFR-004`/`005`/`007`) remain **BLOCKED**.
- **Phases 18–20 (Deployment, CI/CD, Release, Submission):** Docker Compose schema (`postgres:17.2-alpine`, secret-isolated `migrate`, `backend`, Nginx `frontend`), 5 GitHub Actions workflows, security audits + CycloneDX SBOMs, clean archive verification, and `submission/` package complete. Live Docker Compose runtime is **BLOCKED** when Docker Desktop daemon is offline on the host; project root `LICENSE` awaits owner authorization.

---

## Critical Path
`Phase 2 (QNX Env)` -> `Phase 3 (QNX Foundation)` -> `Phase 4 (Native IPC)` -> `Phase 5 (Safety Supervisor)` -> `Phase 6 (RT Scheduling/Deadlines)` -> `Phase 7 (Watchdog)` -> `Phase 9 (FastAPI-QNX Bridge)` -> `Phase 15 (Integration Testing)` -> `Phase 16 (Fault Injection)` -> `Phase 17 (Benchmarking)` -> `Phase 18–19 (Deployment & Release)` -> `Phase 20 (Submission)`.

---

## Phase Status & Deliverables (Phases 2–20)

| Phase | Objective | Key Deliverables | Current Verdict | Evidence Link |
|---|---|---|---|---|
| **Phases 2–8 — QNX C11 Subsystem** | Toolchain config, C11 foundation, IPC protocol, safety engine, RT deadlines, watchdog, telemetry | `qnx/src/**`, `qnx/apps/**`, `qnx/toolchains/qnx_x86_64.cmake` | **PASS (Host C11) / BLOCKED (QNX `qcc` & QEMU)** | [PHASE_0_TO_8_FINAL_AUDIT.md](../audits/PHASE_0_TO_8_FINAL_AUDIT.md) |
| **Phases 9–11 — Bridge, Agents & DB** | `QnxBridgeClient` (`SRT1`+`HMAC`), `DecisionArbitrator`, 7-agent config/validation, SQLAlchemy + Alembic | `backend/qnx_bridge/`, `backend/agents/`, `backend/db/` | **PASS — VERIFIED (Host + PG 17.9)** | [PHASE_9_TO_11_FINAL_AUDIT.md](../audits/PHASE_9_TO_11_FINAL_AUDIT.md) |
| **Phases 12–14 — Security, UI & Observability** | Explicit bootstrap auth, RBAC, session ownership, React/Three.js UI, correlation reconstruction | `backend/api/`, `frontend/src/`, `backend/alembic/` | **PASS — VERIFIED (Host)** | [PHASE_12_TO_14_FINAL_AUDIT.md](../audits/PHASE_12_TO_14_FINAL_AUDIT.md) |
| **Phase 15 — Comprehensive Testing** | Backend integration suites, Playwright E2E, live PG 17.9, Debug/Release CTest | `backend/tests/integration/`, `frontend/e2e/` | **PASS (Host/PG17/E2E) / BLOCKED (QNX)** | [PHASE_15_COMPLETION_REPORT.md](../phase-reports/PHASE_15_COMPLETION_REPORT.md) |
| **Phase 16 — Fault Injection & Reliability** | 15 failure & recovery scenarios (`QNX_TEST_DOUBLE`, C11 engine, SQLite) | `tests/fault_injection/scenarios/` | **PASS (15/15 Host) / BLOCKED (QNX)** | [PHASE_16_COMPLETION_REPORT.md](../phase-reports/PHASE_16_COMPLETION_REPORT.md) |
| **Phase 17 — Performance Benchmarking** | Monotonic timing benchmarks + raw CSV/JSON & history archival | `benchmarks/` | **PASS (Host Preliminary) / BLOCKED (QNX)** | [PHASE_17_COMPLETION_REPORT.md](../phase-reports/PHASE_17_COMPLETION_REPORT.md) |
| **Phase 18 — Deployment & CI/CD** | Docker Compose (`postgres:17.2-alpine`, secret-isolated `migrate`), QEMU scripts, 5 CI workflows | `docker-compose.yml`, `.github/workflows/`, `qnx/scripts/qemu/` | **PASS WITH WARNINGS / BLOCKED (Live Docker & QNX CI)** | [PHASE_18_COMPLETION_REPORT.md](../phase-reports/PHASE_18_COMPLETION_REPORT.md) |
| **Phase 19 — Docs, Security & Release** | Relative-link audit, `/v1/` API docs, `v2.2.0` alignment, `npm audit`/`pip_audit`, CycloneDX SBOMs | `docs/release/`, `docs/API.md`, `CHANGELOG.md` | **PASS WITH WARNINGS (License & `python-jose` Advisory) / BLOCKED (QNX)** | [PHASE_19_COMPLETION_REPORT.md](../phase-reports/PHASE_19_COMPLETION_REPORT.md) |
| **Phase 20 — QNX Hackathon Submission** | Submission package, 5 Mermaid diagrams, screenshots, storyboard, 14-slide outline | `submission/` | **PASS (Content Ready) / BLOCKED (Live QNX Demo)** | [PHASE_20_COMPLETION_REPORT.md](../phase-reports/PHASE_20_COMPLETION_REPORT.md) |
