# Demonstration Script — SurgiSim-RT (`v2.2.0`)

**Note:** When demonstrating on a host without QNX SDP 8.0, explicitly display that the backend is connected to `QNX_TEST_DOUBLE`.

1. **Scene 1 — Introduction:** Open SurgiSim-RT Workstation; state research prototype scope (synthetic anatomy, deterministic QNX safety supervision).
2. **Scene 2 — Authentication:** Attempt invalid login (rejected), then sign in with explicit server credentials (`admin`).
3. **Scene 3 — Anatomical Visualization:** Open Sessions, select organ (`liver` or `brain`), view Three.js 3D organ mesh and critical risk zones.
4. **Scene 4 — Analytical Pipeline:** Propose a far-field safe coordinate `(-5.0, -5.0, -5.0)`; inspect 7-agent risk, compliance, and explanation output.
5. **Scene 5 — Safety Supervision & Arbitration:** Highlight analytical status vs QNX deterministic decision and `correlation_id`.
6. **Scene 6 — Unsafe Action (`BLOCK`):** Propose portal vein penetration `(0.1, 0.2, 0.0)`; verify `compliance_status=BLOCKED`, `can_proceed=false`, `qnx_outcome=BLOCK`.
7. **Scene 7 — Fail-Closed Behavior:** Stop QNX gateway / return `UNAVAILABLE`; verify QNX Safety Banner switches to fail-closed state and refuses approvals.
8. **Scene 8 — Auditability:** Open Audit Log and Post-Simulation Report; verify durable DB reconstruction.
9. **Scene 9 — Engineering Evidence:** Show test counts (`132` backend, `15` fault-injection, `6` Playwright E2E, `1` PG17) and host preliminary benchmarks.
10. **Scene 10 — Conclusion:** Summarize QNX isolation invariant and disclose pending native QNX/QEMU execution.
