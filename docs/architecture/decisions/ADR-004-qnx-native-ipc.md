# ADR-004: Native QNX IPC via ChannelCreate / ConnectAttach / MsgSend-Receive-Reply

**Status:** ACCEPTED (Verified against QNX SDP 8.0 Docs)  
**Context:** `qnx_gateway`, `qnx_supervisor`, and `qnx_monitor` must exchange bounded, deterministic messages and timer pulses.  
**Problem:** Select native QNX IPC mechanism.  
**Alternatives:** (1) POSIX message queues (`mq_send`); (2) Shared memory + semaphores; (3) QNX native synchronous message passing (`ChannelCreate`, `ConnectAttach`, `MsgSend`, `MsgReceive`, `MsgReply`) + `SIGEV_PULSE` timers.  
**Selected Approach:** QNX native synchronous message passing + `SIGEV_PULSE` (`CLOCK_MONOTONIC` `timer_create`).  
**Reasons:** Synchronous `MsgSend`/`MsgReply` provides kernel-managed priority inheritance and zero-polling deterministic blocking; pulses avoid signal-handler complexity.  
**Consequences & Risks:** QNX-specific APIs (`<sys/neutrino.h>`) cannot compile natively on Windows/Linux without QNX SDP 8.0 headers.  
**Verification:** Phase 4 IPC round-trip and priority-inheritance tests on QEMU QNX 8.0.
