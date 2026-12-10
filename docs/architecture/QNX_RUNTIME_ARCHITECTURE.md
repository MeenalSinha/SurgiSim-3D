# QNX 8.0 Runtime Architecture — SurgiSim-RT

**Project:** SurgiSim-RT  
**Target OS:** QNX Neutrino RTOS (QNX SDP 8.0, `x86_64`)  
**Reference Verification:** Consulted official QNX SDP 8.0 documentation for native message passing (`ChannelCreate`, `ConnectAttach`, `MsgSend`, `MsgReceive`, `MsgReply`), POSIX real-time scheduling (`sched_setscheduler`, `SCHED_FIFO`), and monotonic clocks/timers (`CLOCK_MONOTONIC`, `timer_create`, `timer_settime`, `SIGEV_PULSE`).

---

## 1. Process Model Evaluation & Justification

The prompt identifies six logical QNX responsibilities:
1. Command Gateway
2. Safety Supervisor
3. Watchdog Monitor
4. Deadline Monitor
5. Event Logger
6. Metrics Collector

Creating six separate OS processes would introduce unnecessary IPC hops, memory-copy overhead, and complex startup ordering for a single-node safety supervisor. Instead, we evaluate process boundaries by **fault isolation, scheduling priority, memory ownership, and IPC overhead**, and recommend a **3-Process QNX Architecture**:

| Process | Included Responsibilities | Scheduling Policy & Priority | Justification |
|---|---|---|---|
| **`qnx_supervisor`** | Independent Deterministic Safety Supervisor + In-process Deadline Timer Check + Policy Store | `SCHED_FIFO`, High RT Priority (configurable, e.g., `P_SUPERVISOR`) | **Fault Isolation & Determinism:** Isolates safety-policy memory and deterministic evaluation from network/socket parsing. Runs at highest application RT priority so socket I/O cannot preempt safety evaluation. |
| **`qnx_gateway`** | Host-to-QNX TCP/Socket Command Gateway + Protocol Framing/Validation + Request Correlation | `SCHED_FIFO` or `SCHED_RR`, Medium Priority (`P_GATEWAY < P_SUPERVISOR`) | **Security & I/O Boundary:** Isolates untrusted/external socket parsing from the safety supervisor. Uses `ConnectAttach` + `MsgSend` to synchronously forward validated `ActionProposal` messages to `qnx_supervisor`. |
| **`qnx_monitor`** | Watchdog Monitor + Deadline Aggregation + Structured Event Logger + Metrics Collector | `SCHED_FIFO`, Highest Monitor Priority (`P_MONITOR > P_SUPERVISOR`) | **Independent Supervision:** Must outrank `qnx_supervisor` and `qnx_gateway` to detect hung/starved processes via `CLOCK_MONOTONIC` timer pulses (`SIGEV_PULSE`), log fault events, and trip the system into a latched fault state if heartbeats or deadlines fail. |

---

## 2. QNX 8.0 Native API Usage

```mermaid
sequenceDiagram
    participant Host as FastAPI QNX Bridge
    participant GW as qnx_gateway (Medium Prio)
    participant Sup as qnx_supervisor (High Prio)
    participant Mon as qnx_monitor (Monitor Prio)

    Note over Sup: ChannelCreate(0) -> chid_sup
    Note over Mon: ChannelCreate(0) -> chid_mon
    Note over Mon: timer_create(CLOCK_MONOTONIC, SIGEV_PULSE)

    GW->>Sup: ConnectAttach() -> coid_sup
    Mon->>Sup: ConnectAttach() -> coid_health
    Mon->>GW: ConnectAttach() -> coid_gw_health

    Host->>GW: Framed ActionProposal (TCP)
    GW->>Sup: MsgSend(coid_sup, proposal, decision)
    Note over Sup: MsgReceive(chid_sup) -> rcvid
    Note over Sup: clock_gettime(CLOCK_MONOTONIC) start
    Note over Sup: Deterministic Policy Evaluation
    Note over Sup: clock_gettime(CLOCK_MONOTONIC) end
    Sup->>GW: MsgReply(rcvid, EOK, decision)
    GW->>Host: Framed QnxSafetyDecision (TCP)

    loop Every Watchdog Interval (CLOCK_MONOTONIC pulse)
        Mon->>Sup: Heartbeat / Metrics MsgSend (non-blocking / bounded)
        Sup-->>Mon: MsgReply (health, deadline_misses, seq)
    end
```

### Verified QNX 8.0 Primitives
- **Synchronous IPC:** `ChannelCreate(0)` (server channel), `ConnectAttach(ND_LOCAL_NODE, pid, chid, _NTO_SIDE_CHANNEL, 0)` (client connection), `MsgSend()` (blocks sender until server replies, providing built-in priority inheritance in QNX), `MsgReceive()` (receives message or `_pulse`), `MsgReply()` (unblocks sender with decision payload).
- **Timers & Pulses:** `timer_create(CLOCK_MONOTONIC, &sigev, &timer_id)` with `sigev_notify = SIGEV_PULSE` and `timer_settime()` for jitter-free periodic watchdog ticks without POSIX signals overhead.
- **Monotonic Timing:** `clock_gettime(CLOCK_MONOTONIC, &ts)` for immune-to-wall-clock-jump deadline and latency measurement.
- **Real-Time Scheduling:** `sched_setscheduler(0, SCHED_FIFO, &param)` (requires root or `PROCMGR_AID_PRIORITY` ability under QNX 8.0 security policies).

---

## 3. Memory Ownership & Lifecycle

- No dynamic heap allocation (`malloc`/`new`) inside the `qnx_supervisor` hot evaluation loop after startup policy load; all policy tables and evaluation buffers are pre-allocated at initialization.
- Startup order enforced by QNX boot/startup script: `qnx_supervisor` -> `qnx_monitor` -> `qnx_gateway` (gateway only opens host listening port after `qnx_supervisor` channel is registered and healthy).
