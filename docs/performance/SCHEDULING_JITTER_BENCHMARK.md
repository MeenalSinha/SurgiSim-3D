# Real-Time Scheduling Jitter Benchmark (Phase 17)

**Status:** **BLOCKED**  
Real-time `SCHED_FIFO` priority scheduling jitter and QNX monotonic timer wake-up jitter (`NFR-005`) cannot be measured on Windows 11 host (`surgisim_rt_apply_scheduling` returns `SURGISIM_ERR_NOT_READY` on non-QNX hosts). Requires QNX SDP 8.0 native target execution.
