# ADR-010: Testing and CI/CD Strategy (Dual-Tier Runner Split)

**Status:** ACCEPTED  
**Context:** QNX SDP 8.0 is proprietary and not installed on standard GitHub-hosted runners.  
**Problem:** Design CI/CD that tests host components automatically while keeping QNX verification honest.  
**Alternatives:** (1) Mock QNX everywhere and claim full pass; (2) Split CI into GitHub-hosted host/double suite + self-hosted/gated QNX SDP 8.0 + QEMU suite.  
**Selected Approach:** Dual-tier CI: standard runners run lint, host unit/API tests (using explicitly labeled `QNX_TEST_DOUBLE`), and Docker builds; QNX compilation and QEMU integration/benchmarking run on a QNX-licensed runner.  
**Reasons:** Enforces Global Rules 2 and 5 (never present test doubles as genuine QNX integration).  
**Consequences & Risks:** Full QNX CI requires provisioning a licensed runner in Phase 2/18.  
**Verification:** Phase 15 & Phase 18 CI pipeline runs.
