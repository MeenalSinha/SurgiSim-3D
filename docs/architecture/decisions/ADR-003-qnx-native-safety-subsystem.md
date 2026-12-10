# ADR-003: QNX 8.0 Native Safety Subsystem (3-Process Model)

**Status:** ACCEPTED (Pending Phase 2 QNX SDP 8.0 Provisioning)  
**Context:** SurgiSim-RT requires independent deterministic safety supervision, watchdog, and deadline monitoring on QNX SDP 8.0 (`x86_64`).  
**Problem:** Define QNX process boundaries (`qnx_supervisor`, `qnx_gateway`, `qnx_monitor` vs. 6 separate processes vs. monolith).  
**Alternatives:** (1) Single monolith process; (2) 6 separate processes; (3) 3-process model (`qnx_supervisor`, `qnx_gateway`, `qnx_monitor`).  
**Selected Approach:** 3-process model: `qnx_supervisor` (`SCHED_FIFO` high), `qnx_gateway` (socket/framing isolation, medium), `qnx_monitor` (watchdog/deadline/events, monitor priority).  
**Reasons:** Balances fault isolation (socket parsing separated from policy memory) with minimal IPC hops.  
**Consequences & Risks:** Requires QNX SDP 8.0 license and QEMU setup in Phase 2 (`NOT INSTALLED` in Phase 0).  
**Verification:** Native compilation with `qcc`/`q++` and QEMU x86_64 execution in Phases 2–7.
