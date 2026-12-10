# ADR-009: Structured Logging & End-to-End Correlation

**Status:** ACCEPTED  
**Context:** Host already has `JSONFormatter` and `RequestIDMiddleware` (`X-Request-ID`); QNX needs real-time event logging without blocking `SCHED_FIFO` threads.  
**Problem:** Unify observability across React, FastAPI, DB, and QNX.  
**Alternatives:** (1) Unstructured stdout; (2) Correlated structured JSON logs on Host + lock-free/bounded event ring in QNX exported via `qnx_monitor`.  
**Selected Approach:** Propagate `request_id` / `correlation_id` from FastAPI into `ActionProposal` -> QNX -> `QnxSafetyDecision` -> `AUDIT_EVENTS`. QNX `qnx_monitor` collects structured events asynchronously from `qnx_supervisor` so RT evaluation never blocks on disk/console I/O.  
**Reasons:** Full end-to-end traceability without violating real-time determinism.  
**Consequences & Risks:** Bounded ring buffer may drop oldest debug events under extreme flood (critical fault events prioritized).  
**Verification:** Phase 8 & Phase 14 correlation trace tests.
