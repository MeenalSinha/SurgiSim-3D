# Requirement Traceability Matrix (RTM) — SurgiSim-RT

**Project:** SurgiSim-RT  
**Date:** 2026-12-10

| Req ID | Component | Architecture / ADR | Config Dependencies | Security Implications | Test Cases (Planned) | Acceptance Criteria | Release Evidence |
|---|---|---|---|---|---|---|---|
| **FR-001** | `api/auth.py`, Frontend Login | `TARGET_SYSTEM_ARCHITECTURE.md`, `THREAT_MODEL.md` | `JWT_SECRET`, `BOOTSTRAP_ADMIN_PASSWORD` | Eliminates SEC-001, SEC-002 | `test_auth_required`, `test_no_default_admin` | Protected routes return `401`; no hardcoded creds | Phase 12 & 15 test logs |
| **FR-002** | `db/`, `main.py` | `DATABASE_DESIGN.md`, ADR-007 | `DATABASE_URL` | Prevents cross-session tampering (SEC-003) | `test_session_ownership`, `test_session_delete` | Cross-user access returns `403` | Phase 11 & 12 test logs |
| **FR-003** | `InputAgent`, `AnatomyAgent`, `OrganViewer` | `TARGET_SYSTEM_ARCHITECTURE.md`, ADR-001 | `ANATOMY_LIBRARY_PATH`, `CLINICAL_GUIDELINES_PATH` | Validated synthetic data only | `test_anatomy_parity`, `test_organ_viewer` | 3D zone radius matches `patient_adjusted_radius` | Phase 10 & 13 test logs |
| **FR-004** | `QnxBridgeClient`, `qnx_gateway` | `FAILURE_MODES_AND_RECOVERY.md`, ADR-005 | `QNX_GATEWAY_HOST`, `QNX_GATEWAY_PORT` | Prevents unverified approvals | `test_qnx_preflight_gate` | Unhealthy/mismatched QNX -> `FAIL_CLOSED` | Phase 9 & 16 test logs |
| **FR-005** | FastAPI Pydantic, `RiskAnalysisAgent`, `qnx_gateway` | `IPC_AND_COMMUNICATION_PROTOCOL.md` | `QNX_MAX_MESSAGE_BYTES` | Blocks `NaN`/`Inf`/oversized payloads | `test_nan_raises`, `test_bounds_rejected` | `422` / `ValueError` / QNX `INVALID` | Phase 10 & 15 test logs |
| **FR-006** | `AgentOrchestrator`, 7 Agents | `TARGET_SYSTEM_ARCHITECTURE.md`, ADR-002 | `RISK_MODEL_CONFIG_PATH` | Distinguishes math model from ML | `test_async_orchestrator`, `test_explain_contract` | All 7 agents async; `risk_models.json` loaded | Phase 10 test logs |
| **FR-007** | `qnx_supervisor` | `QNX_RUNTIME_ARCHITECTURE.md`, ADR-003, ADR-004 | `SAFETY_POLICY_BUNDLE_PATH`, `QNX_SCHED_POLICY` | Isolated deterministic authority | `test_qnx_supervisor_rules` | Returns `ALLOW`/`FLAG`/`BLOCK` + `duration_ns` | Phase 5 QEMU test logs |
| **FR-008** | `DecisionArbitrator` | `DECISION_ARBITRATION.md`, ADR-006 | `QNX_REQUEST_TIMEOUT_MS` | Non-overridable QNX `BLOCK` & fail-closed | `test_arbitration_matrix`, `test_fail_closed` | 100% matrix conformance | Phase 9 & 16 test logs |
| **FR-009** | `qnx_monitor`, `qnx_supervisor` | `QNX_RUNTIME_ARCHITECTURE.md`, `FAILURE_MODES_AND_RECOVERY.md` | `QNX_DECISION_DEADLINE_NS`, `QNX_WATCHDOG_INTERVAL_MS` | Detects hung/starved RT tasks | `test_watchdog_trip`, `test_deadline_miss` | `SIGSTOP` trips fault latch | Phase 6 & 7 QEMU logs |
| **FR-010** | `AuditAgent`, `db/` | `DATABASE_DESIGN.md`, ADR-007, ADR-009 | `DATABASE_URL` | Append-only audit integrity | `test_audit_append_only`, `test_atomic_commit` | `UPDATE`/`DELETE` blocked on audit rows | Phase 11 & 14 test logs |
| **FR-011** | `GET /v1/report`, `ReportModal` | `USE_CASES.md` | — | Authorized access only | `test_report_authorized`, `test_report_qnx_fields` | Report reconstructs analytical + QNX decisions | Phase 14 & 15 test logs |
| **FR-012** | `Settings`, QNX config loader | `CONFIGURATION_SPECIFICATION.md`, ADR-008 | All mandatory env/file settings | No silent fail-open defaults | `test_missing_secret_exits`, `test_missing_policy_exits` | Startup halts on missing/invalid config | Phase 10 & 16 test logs |
| **NFR-001..003** | Arbitrator, QNX, DB | `FAILURE_MODES_AND_RECOVERY.md` | Same as FR-004, FR-008 | Fail-closed reliability | Phase 16 fault-injection suite | 100% fault scenarios fail closed | Phase 16 report |
| **NFR-004..007** | QNX & Backend | `QNX_RUNTIME_ARCHITECTURE.md` | `QNX_SCHED_POLICY`, `QNX_DECISION_DEADLINE_NS` | Resource & DoS bounds | Phase 17 benchmark suite | Empirical targets established in Phase 17 (`TBD` now) | Phase 17 benchmark report |
| **NFR-008..010** | Auth, QNX Bridge, DB | `THREAT_MODEL.md` | `JWT_SECRET`, `QNX_IPC_HMAC_KEY` | Zero hardcoded secrets; replay/tamper defense | Phase 12 & 16 security tests | Static scan clean; tamper rejected | Phase 19 security audit |
| **NFR-011..012** | Repo, CI/CD, QNX | `BUILD_AND_DEPLOYMENT_ARCHITECTURE.md`, ADR-010 | Toolchain env (`QNX_HOST`, `QNX_TARGET`) | Reproducible builds | CI lint, `pytest`, `vitest`, `qcc` | Clean builds on host & QNX SDP 8.0 | Phase 18 CI logs |
