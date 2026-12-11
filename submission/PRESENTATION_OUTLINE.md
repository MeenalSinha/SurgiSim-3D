# Presentation Outline (14 Slides)

1. **Title & Overview:** SurgiSim-RT — Real-Time Surgical Simulation & Safety Supervision on QNX 8.0 (`v2.2.0`).
2. **Problem & Motivation:** Why analytical AI/scoring must be decoupled from deterministic safety enforcement.
3. **Solution:** Dual-plane architecture (Python 7-Agent Analytics + Independent C11 QNX Supervisor).
4. **Overall Architecture:** React/Three.js -> FastAPI -> `SRT1`/`HMAC-SHA256` -> QNX -> PostgreSQL 17.
5. **Seven-Agent Analytical Pipeline:** Input, Anatomy, Simulation, Mathematical Risk, Compliance, Explainability, Audit.
6. **QNX Safety Supervisor:** Canonical SHA-256 policy validation, deterministic `ALLOW`/`FLAG`/`BLOCK`, `QNX BLOCK` precedence.
7. **Real-Time Scheduling & Watchdog:** `CLOCK_MONOTONIC` deadlines, `SCHED_FIFO` design, heartbeat fault latching.
8. **Communication & Security:** `SRT1` framing, constant-time `HMAC-SHA256`, replay HWM persistence, JWT + RBAC.
9. **Fault Injection & Reliability:** All 15 failure scenarios passing on host (`QNX_TEST_DOUBLE` + C11 + SQLite).
10. **Performance Measurements:** Host C11 (`p50=0.0003 ms`), Bridge (`0.2146 ms`), E2E (`65.77 ms`); QNX native `TBD (BLOCKED)`.
11. **Frontend Demonstration:** 3D Three.js workstation, fail-closed safety banner, durable report modal.
12. **Testing & CI/CD:** `132` backend, `1` PG17, `6` Playwright, `11` Vitest, `4/5` CTest, 5 GitHub Actions workflows.
13. **Engineering Limitations:** Synthetic data, non-clinical research scope, QNX SDP 8.0/QEMU pending on host.
14. **Conclusion:** Reproducible, fail-closed safety architecture ready for licensed QNX 8.0 target execution.
