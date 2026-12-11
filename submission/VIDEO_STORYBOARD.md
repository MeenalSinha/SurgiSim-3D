# Silent Demonstration Video Storyboard (~3 Minutes)

- **Audio:** Silent (no narration or music); clear on-screen captions only.
- **Labeling Rule:** Visibly display `[HOST QNX_TEST_DOUBLE]` whenever QNX SDP 8.0 hardware/QEMU is not attached.

| Time | Scene | Visual | On-Screen Caption |
|---|---|---|---|
| 0:00–0:20 | Intro & Login | LoginView -> invalid password -> valid sign-in | "SurgiSim-RT v2.2.0 — Research Prototype. Explicit JWT Auth & RBAC." |
| 0:20–0:45 | 3D Anatomy & Sessions | Session creation (`brain`) + Three.js 3D organ & risk zones | "Synthetic 3D anatomical model with 1:1 backend/QNX geometry parity." |
| 0:45–1:15 | Safe Action | Simulate `(-5.0, -5.0, -5.0)` -> `APPROVED` | "7-Agent Analytical Pipeline + Deterministic QNX Bridge (`SRT1` + `HMAC-SHA256`)." |
| 1:15–1:45 | Critical Zone `BLOCK` | Simulate `(0.1, 0.2, 0.0)` -> `BLOCKED` | "QNX BLOCK enforces fail-safe halt; analytical agents cannot override." |
| 1:45–2:15 | Fail-Closed Outage | QNX unavailable -> Fail-Closed Safety Banner | "Supervision unavailable -> FAIL_CLOSED (`can_proceed = false`)." |
| 2:15–2:45 | Audit & Report | System Health + Post-Simulation Report | "Append-only SQL audit & correlation-ID trace reconstruction." |
| 2:45–3:00 | Verification & Limits | Evidence slide (`132` backend, `15` FI, `6` E2E; QNX native pending) | "Host-verified release candidate; native QNX 8.0 validation pending." |
