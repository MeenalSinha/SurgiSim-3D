# Target System Architecture — SurgiSim-RT

**Project:** SurgiSim-RT  
**Date:** 2026-12-10  
**Architectural Principle:** Strict separation between **analytical intelligence** (Python 7-agent pipeline) and **independent deterministic safety supervision** (native QNX 8.0 subsystem), reconciled by a **fail-closed Decision Arbitrator**.

---

## 1. Layered Architecture Overview

```mermaid
flowchart TB
    subgraph L1["A. Presentation Layer (React 18 + Three.js / R3F)"]
        UI["Interactive 3D OrganViewer, Login, Session Selector"]
        Telemetry["QNX Safety Status, Risk/Compliance/Explanation/Audit Panels"]
    end

    subgraph L2["B. Application Layer (FastAPI Gateway)"]
        Auth["JWT Auth, RBAC, Session Ownership"]
        Val["Pydantic v2 Validation & Rate Limiter"]
        Bridge["QNX Bridge Client (Fail-Closed)"]
        Arb["Decision Arbitrator"]
    end

    subgraph L3["C. Analytical Layer (Python 7-Agent Pipeline)"]
        Orc["AgentOrchestrator"]
        Agents["Input -> Anatomy -> Simulation -> Risk -> Compliance -> Explainability -> Audit"]
    end

    subgraph L4["D. Native QNX 8.0 Layer (QEMU x86_64 / QNX Target)"]
        GW["qnx_gateway (Host-QNX Bridge & Framing)"]
        Sup["qnx_supervisor (SCHED_FIFO Deterministic Safety Engine)"]
        WD["qnx_monitor (Watchdog, Deadline & Event Logger)"]
        GW <-->|"Native IPC: MsgSend / MsgReceive / MsgReply"| Sup
        WD -.->|"Pulses & Health Probes (CLOCK_MONOTONIC)"| GW
        WD -.->|"Pulses & Health Probes (CLOCK_MONOTONIC)"| Sup
    end

    subgraph L5["E. Persistence & Observability Layer"]
        DB[("PostgreSQL (Prod) / SQLite WAL (Dev)")]
        Logs["Structured JSON Logs + QNX Event Ring/Stream"]
    end

    UI -->|HTTPS / REST + Bearer JWT| Auth
    Auth --> Val --> Orc
    Orc --> Agents
    Val --> Bridge
    Bridge <-->|"TCP/TLS Framed Binary/JSON Protocol"| GW
    Agents --> Arb
    Bridge --> Arb
    Arb --> Agents
    Arb --> DB
    Orc --> DB
    L2 --> Logs
    L4 --> Logs
```

---

## 2. Layer Responsibilities & Boundaries

| Layer | Technology | Responsibilities | Data Ownership | Trust & Failure Boundaries |
|---|---|---|---|---|
| **A. Presentation** | React 18, Vite, Three.js, R3F, Tailwind | 3D visualization, user login, action proposal, displaying reconciled decisions & QNX status | Ephemeral UI state only | Untrusted client; cannot bypass backend arbitration or forge safety approvals. |
| **B. Application** | FastAPI, Pydantic v2 | Auth/RBAC, session lifecycle, input validation, QNX bridge, **Decision Arbitration** | Session & arbitration coordination | Trust boundary for all client input; fails closed if QNX Bridge errors or times out. |
| **C. Analytical** | Python 7-Agent Pipeline | Patient normalization, synthetic anatomy, mathematical risk scoring, compliance advisory, template XAI, audit formatting | Analytical assessments | Advisory/analytical only; **never** allowed to override a QNX `BLOCK` or QNX outage. |
| **D. Native QNX** | QNX SDP 8.0, C/C++ | Command gateway, native IPC, deterministic policy evaluation, `SCHED_FIFO` scheduling, watchdog, deadline monitoring, event logging | QNX policy state & real-time telemetry | Isolated OS/VM boundary; independent deterministic authority returning `ALLOW` \| `FLAG` \| `BLOCK`. |
| **E. Persistence** | PostgreSQL / SQLite (WAL) | Users, sessions, actions, analytical assessments, QNX decisions, arbitration results, append-only audit log | Durable system of record | Append-only audit integrity; transactional boundary around action persistence. |

---

## 3. Deployment Boundaries

- **Host Environment (Docker / Host OS):** Runs Frontend (Nginx/Vite), FastAPI Application + 7-Agent Analytical Layer, and PostgreSQL (or SQLite in local dev).
- **QNX Target Environment (QEMU x86_64 or QNX 8.0 Hardware):** Runs QNX Neutrino 8.0 microkernel, `qnx_gateway`, `qnx_supervisor`, and `qnx_monitor`, communicating with the FastAPI QNX Bridge over an isolated host-guest TCP/virtio-net socket.
