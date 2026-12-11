# Demonstration Script — SurgiSim-RT (`v2.2.0`)

> **Supervision & Credential Disclosure:**  
> - When demonstrating on a host without licensed QNX SDP 8.0 hardware or QEMU, start the isolated `QNX_TEST_DOUBLE` server (never present it as live QNX hardware execution).  
> - Authentication requires an account provisioned via `BOOTSTRAP_ADMIN_PASSWORD` in your local `.env` or secret manager, or created by an admin via `POST /v1/admin/users`. No default password is committed in source.

1. **Scene 1 — Introduction:** Open SurgiSim-RT Workstation (`http://127.0.0.1:5173`); explain research prototype scope (synthetic anatomy, deterministic safety supervision, non-clinical).
2. **Scene 2 — Authentication:** Attempt an invalid login (rejected with HTTP `401`), then sign in using the explicitly provisioned username and password from your local `.env`.
3. **Scene 3 — Anatomical Visualization:** Open **Sessions**, select an organ (default `liver` or create `brain`), inspect the 3D Three.js organ mesh and critical risk zones.
4. **Scene 4 — Safe Action & Analytical Pipeline:** Submit far-field coordinate `(-5.0, -5.0, -5.0)` (`incision`) — verified outside liver critical zones; 7-agent analytical pipeline and deterministic policy both evaluate to safe (`ALLOW` -> `APPROVED`).
5. **Scene 5 — Safety Supervision & Arbitration:** Inspect the QNX Supervision badge, explanation contract, and `correlation_id` in the UI.
6. **Scene 6 — Unsafe Critical Zone (`BLOCK`):** Submit `(0.1, 0.2, 0.0)` (`liver` `portal_vein` center in `qnx/config/safety_policy.example.json`); verify `compliance_status=BLOCKED`, `can_proceed=false`, and `qnx_outcome=BLOCK`.
7. **Scene 7 — Fail-Closed Outage:** Stop the QNX gateway (or run without QNX started); verify `/v1/health` reports `ready_for_supervised_simulation: false` and the UI displays the red fail-closed **QNX Safety Banner**.
8. **Scene 8 — Auditability & Restart Continuity:** Reload the browser, open **System Health** (admin) and **View Report**, and verify persistent DB-reconstructed audit and QNX decision history.
9. **Scene 9 — Verification Evidence:** Summarize host test counts, `15/15` fault-injection tests, and host preliminary benchmark figures (vs `TBD` for native QNX).
10. **Scene 10 — Conclusion:** Summarize strict isolation (`QNX BLOCK` cannot be overridden by analytical scoring) and pending licensed QNX 8.0 target execution.
