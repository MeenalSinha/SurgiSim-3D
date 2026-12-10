# User Workflows & Use Cases — SurgiSim-RT

**Project:** SurgiSim-RT  
**Date:** 2026-12-10

---

## Workflow A — Simulation Initialization

1. User authenticates via `POST /v1/token` (interactive login; no hardcoded frontend admin auto-login).
2. User creates or selects an owned simulation session.
3. User loads a synthetic anatomical model (demo or custom patient profile).
4. System validates configuration, anatomical definitions, and policy version hashes.
5. System initializes the simulation environment and verifies **QNX subsystem health and policy version parity** before enabling supervised actions.

## Workflow B — Simulated Instrument Action

1. User interacts with the 3D anatomical model in `OrganViewer` and proposes a simulated instrument action (`x, y, z, action_type`).
2. Frontend submits `ActionProposal` to `POST /v1/simulate`.
3. Backend validates authentication, session ownership, rate limits, and finite coordinate bounds.
4. Analytical 7-agent pipeline evaluates the action (`SimulationAgent` -> `RiskAnalysisAgent` -> `ComplianceGuardrailAgent` -> `ExplainabilityAgent`).
5. Backend forwards `ActionProposal` (with correlation ID and policy version) to the QNX Command Gateway.
6. QNX Safety Supervisor independently evaluates the action under `SCHED_FIFO` within the configured deadline using `CLOCK_MONOTONIC` and returns `QnxSafetyDecision` (`ALLOW` | `FLAG` | `BLOCK`).
7. Backend Decision Arbitrator reconciles analytical and QNX decisions (QNX `BLOCK` and any QNX fault are non-overridable).
8. `AuditAgent` persists the `FinalArbitrationResult` to the append-only audit store.
9. Frontend displays the reconciled decision, risk/compliance overlays, QNX telemetry, and explanation.

## Workflow C — QNX Failure (Fail-Closed)

1. A proposed action is submitted while the QNX supervisor is crashed, unreachable, timed out, or returns a malformed/mismatched-version response.
2. FastAPI QNX Bridge / Gateway detects the failure (socket error, timeout, CRC/schema failure, or stale sequence).
3. Decision Arbitrator immediately resolves to **FAIL CLOSED** (`can_proceed = false`, `final_decision = FAIL_CLOSED`).
4. The action is **not** committed to simulation state as approved.
5. A structured failure event and audit record are persisted.
6. Frontend displays an explicit `QNX SUPERVISOR UNAVAILABLE — FAIL CLOSED` banner and disables approval-dependent progression.
7. Recovery is permitted only after the QNX subsystem passes configured health/heartbeat checks and policy-version verification.

## Workflow D — Audit and Performance Review

1. Authorized user selects an owned simulation session (or admin views permitted sessions).
2. System loads paginated action history from the append-only audit store.
3. System reconstructs analytical assessments, QNX decisions, arbitration outcomes, timestamps (`UTC` + QNX `CLOCK_MONOTONIC` duration), and rule IDs.
4. User inspects detailed event records and exports an authorized session report via `GET /v1/report`.
