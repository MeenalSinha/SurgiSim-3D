# Testing Strategy — SurgiSim-RT

**Project:** SurgiSim-RT  
**Date:** 2026-12-10

---

## 1. Test Pyramid & Verification Tiers

Per Global Engineering Rule 5, every test result must explicitly state its execution tier:
- **Unit Tested (Host / Isolated Test Double)**
- **API / Integration Tested (Host + DB)**
- **Tested on QEMU (QNX 8.0 x86_64 Emulated)**
- **Tested on Native QNX Hardware** (if available)

An isolated QNX test double may be used **only** for host unit/CI tests and must be clearly labeled `QNX_TEST_DOUBLE` — never presented as genuine QNX integration.

---

## 2. Test Suites by Layer

| Layer | Scope | Tooling | Key Test Cases |
|---|---|---|---|
| **Backend Unit & Agent** | All 7 agents, `RiskAnalysisAgent` math + `NaN`/`Inf`, `ComplianceGuardrailAgent` fail-closed, `DecisionArbitrator` matrix, `Settings` validation | `pytest`, `pytest-asyncio` | All 9 arbitration matrix cells; missing policy/secret startup failure; `ExplainabilityAgent` schema contract. |
| **Backend API, Auth & DB** | `/v1/*` endpoints, JWT, RBAC, cross-session `403`, rate limiting, Alembic migrations, append-only audit | `pytest`, `httpx` (`TestClient` / `AsyncClient`) | Login rate limit; User A blocked from User B session; DB outage fails closed (`503`). |
| **QNX Native** | `qnx_supervisor` deterministic rules, `qnx_gateway` framing/HMAC/replay, `qnx_monitor` watchdog & deadline tracking | QNX C/C++ test harness (`qcc`), QEMU x86_64 | `MsgSend`/`MsgReceive`/`MsgReply` round-trip; `CLOCK_MONOTONIC` deadline miss detection; `SIGSTOP` watchdog trip. |
| **Frontend** | Component rendering, login flow, `OrganViewer` radius parity, `ExplanationPanel` contract, QNX offline fail-closed banner | `vitest`, `@testing-library/react`, `eslint`, Playwright | `BLOCKED` and `FAIL_CLOSED` UI states; WebGL error boundary; session reset. |
| **Full-System & Fault Injection** | Browser/API -> FastAPI -> TCP/HMAC -> QEMU QNX 8.0 | `pytest` E2E + fault scripts | Kill `qnx_supervisor`, kill `qnx_gateway`, inject 2s delay, corrupt HMAC, mismatch `policy_sha256` -> all must `FAIL_CLOSED`. |
| **Performance (Phase 17)** | QNX decision latency, native IPC latency, end-to-end latency, `SCHED_FIFO` jitter, memory/CPU | `CLOCK_MONOTONIC` histograms + `benchmarks/` | Host preliminary baselines measured (`safety_engine_host`, `bridge_roundtrip`, `end_to_end_api`, `concurrency_load` — all 0 errors); native QNX `qcc`/QEMU metrics **BLOCKED**. |
