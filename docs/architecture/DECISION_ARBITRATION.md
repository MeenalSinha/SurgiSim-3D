# Decision Arbitration Architecture — SurgiSim-RT

**Project:** SurgiSim-RT  
**Date:** 2026-12-10  
**Core Invariant:** Analytical intelligence advises; **QNX deterministic safety supervision governs**. Any uncertainty, timeout, or invalid response from QNX **must fail closed**.

---

## 1. Decision Definitions

- **QNX `ALLOW`:** Action satisfies all QNX deterministic safety policies within the configured deadline.
- **QNX `FLAG`:** Action is permitted only with elevated caution/monitoring (e.g., proximity warning) and must be surfaced as `FLAGGED`.
- **QNX `BLOCK`:** Action violates a critical deterministic safety rule (e.g., critical structure penetration or catastrophic threshold) and **must not proceed**.
- **Arbitrator `FAIL CLOSED`:** QNX subsystem is unavailable, timed out, returned an invalid/corrupted response, missed its safety-critical deadline in fault mode, or has a policy version mismatch. Action is **rejected** (`can_proceed = false`).

---

## 2. Formal Arbitration Matrix

| Analytical Result (`ComplianceGuardrailAgent`) | QNX Result (`QnxSafetyDecision`) | Final Reconciled Decision | `can_proceed` | Simulation State Impact |
|---|---|---|---|---|
| `APPROVED` (or `ADVISORY`) | `ALLOW` | `APPROVED` (or `ADVISORY`) | `true` | Action recorded as approved; 3D marker rendered. |
| `APPROVED` (or `ADVISORY`) | `FLAG` | `FLAGGED` | `true` (with caution) | Action recorded as flagged; warning banner & pulse shown. |
| `FLAGGED` | `ALLOW` | `FLAGGED` | `true` (with caution) | Action recorded as flagged. |
| `FLAGGED` | `FLAG` | `FLAGGED` | `true` (with caution) | Action recorded as flagged. |
| `BLOCKED` | `ALLOW` / `FLAG` | `BLOCKED` | `false` | Action **blocked**; not committed as approved; zone highlighted. |
| `APPROVED` / `ADVISORY` / `FLAGGED` / `BLOCKED` | `BLOCK` | `BLOCKED` | `false` | Action **blocked**; QNX `BLOCK` is absolute. |
| Any valid analytical result | **Unavailable** | `FAIL_CLOSED` | `false` | Action **rejected**; failure logged; UI shows supervisor offline. |
| Any valid analytical result | **Timeout** | `FAIL_CLOSED` | `false` | Action **rejected**; timeout logged; bridge resets connection. |
| Any valid analytical result | **Invalid / Version Mismatch** | `FAIL_CLOSED` | `false` | Action **rejected**; integrity/version fault logged. |

---

## 3. Non-Overridability & Bypass Prevention

1. **No AI Override:** `ExplainabilityAgent` executes *after* or *alongside* analytical evaluation, and its output is purely descriptive. It has zero authority to alter `final_decision` or `can_proceed`.
2. **No Frontend Bypass:** The frontend never computes `can_proceed` locally; it renders only the `FinalArbitrationResult` persisted by the backend.
3. **Fail-Closed Default:** `FinalArbitrationResult` initializes `can_proceed = False` and `final_decision = "FAIL_CLOSED"`; it can transition to `APPROVED`/`FLAGGED` only via explicit, verified QNX `ALLOW`/`FLAG` + non-blocked analytical status.


---

## Phase 12–14 Integration Notes
- **Frontend Authority (`Phase 13`):** `QnxSafetyBanner.jsx` and `App.jsx` render only the backend-persisted `arbitration` and `qnx_decision` (`ALLOW` / `FLAG` / `BLOCK` / `UNAVAILABLE`). The UI never independently approves actions.
- **Correlation Traceability (`Phase 14`):** Every arbitrated decision is tagged with `correlation_id`, persisted to `simulation_actions`, `audit_events`, and `system_events`, and reconstructible via `GET /v1/audit/reconstruct/{correlation_id}`.
