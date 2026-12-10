# ADR-006: Fail-Closed Decision Arbitration

**Status:** ACCEPTED  
**Context:** Analytical pipeline (`RiskAnalysisAgent`, `ComplianceGuardrailAgent`, `ExplainabilityAgent`) and QNX `qnx_supervisor` both evaluate proposed actions.  
**Problem:** Reconcile analytical and QNX decisions safely.  
**Alternatives:** (1) Analytical overrides QNX; (2) Majority vote; (3) Fail-closed arbitration where QNX `BLOCK` and any QNX fault/timeout/invalid response are non-overridable.  
**Selected Approach:** Strict fail-closed arbitration (`DECISION_ARBITRATION.md`). Default `can_proceed = False`.  
**Reasons:** Central architectural principle: analytical AI must never override independent deterministic safety supervision.  
**Consequences & Risks:** QNX outage halts action approvals until QNX recovers and passes health + policy parity checks.  
**Verification:** Phase 9 matrix unit tests + Phase 16 fault injection.
