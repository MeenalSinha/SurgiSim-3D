# Project Overview — SurgiSim-RT

SurgiSim-RT evolves a 3D surgical simulation prototype into a deterministic safety-supervised research platform combining:

1. **Interactive 3D Anatomical Workstation:** React 18, Three.js, and React Three Fiber with 1:1 synthetic organ/risk-zone geometry parity.
2. **Seven-Agent Analytical Pipeline:** Input, Anatomy, Simulation, Mathematical Risk Analysis (distance-based scoring and weighted calculations), Compliance, Explainability, and Audit agents.
3. **Independent QNX 8.0 Safety Subsystem (`qnx/`):** C11 `qnx_supervisor`, `qnx_gateway`, and `qnx_monitor` providing deterministic `ALLOW`/`FLAG`/`BLOCK` evaluation, `CLOCK_MONOTONIC` deadline enforcement, watchdog fault latching, and structured telemetry.
4. **Fail-Closed Arbitration:** `QNX BLOCK` cannot be overridden by analytical agents; unavailable, tampered, stale, or late supervision fails closed (`FAIL_CLOSED`).
