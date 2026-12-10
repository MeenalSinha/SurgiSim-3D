# Product Requirements Document (PRD) — SurgiSim-RT

**Product Name:** SurgiSim-RT (Real-Time Surgical Simulation & Safety Supervision on QNX 8.0)  
**Target Competition:** QNX Global Hackathon 2026 (Robotics & Medical)  
**Status:** Phase 1 Design Blueprint  
**Base System:** SurgiSim-3D (Phase 0 Audited)

---

## 1. Vision & Purpose

**Vision:** To demonstrate a production-grade architectural separation between **analytical intelligence** (multi-agent risk modeling and explainability) and **independent deterministic real-time safety supervision** running natively on **QNX Neutrino RTOS (SDP 8.0)**.

**Purpose:** SurgiSim-RT is an engineering research prototype that simulates interactive 3D surgical instrument actions on synthetic anatomical models and enforces deterministic, fail-closed safety policies via an isolated QNX 8.0 subsystem before any action is approved.

## 2. Core Problem & Proposed Solution

- **Core Problem:** In the baseline SurgiSim-3D prototype, analytical risk scoring, compliance guardrails, and state persistence all execute inside a single Python FastAPI process. A software bug, missing policy file, or process hang in the analytical layer can silently fail open (`APPROVED`), and there is no real-time deterministic supervisor, deadline enforcement, or independent watchdog.
- **Proposed Solution:** Evolve SurgiSim-3D into SurgiSim-RT by:
  1. Preserving and hardening the 3D React/Three.js UI and 7-agent Python analytical pipeline.
  2. Introducing a native C/C++ **QNX 8.0 Safety Supervision Subsystem** using QNX message passing (`ChannelCreate`/`ConnectAttach`/`MsgSend`/`MsgReceive`/`MsgReply`), `SCHED_FIFO` real-time scheduling, and `CLOCK_MONOTONIC` deadline/watchdog monitoring.
  3. Enforcing a strict **fail-closed Decision Arbitration Engine** in FastAPI: QNX `BLOCK` or any QNX unavailability/timeout/invalid response can never be overridden by analytical approval or AI explanations.

## 3. Intended Users

1. **Simulation Researcher / Surgical Robotics Engineer:** Evaluates anatomical trajectories, safety policy enforcement, and real-time supervision telemetry.
2. **Safety & Systems Auditor:** Inspects append-only audit trails, QNX deadline/watchdog metrics, and policy version provenance.
3. **System Administrator:** Manages users, configuration, and subsystem health.

## 4. Scope & Non-Goals

### In Scope
- Interactive 3D visualization of synthetic organs (`liver`, `brain`, `kidney`) and critical zones.
- Multi-session authenticated simulation workflow with RBAC and session ownership.
- 7-agent Python analytical pipeline (mathematical risk scoring + template-based explainability).
- Native QNX 8.0 safety supervisor, command gateway, watchdog, deadline monitor, and event logger running on QEMU x86_64 (and QNX target hardware if available).
- Fail-closed host-to-QNX bridge and decision arbitration.
- Versioned, centrally validated configuration and safety policies.

### Non-Goals & Medical/Safety Boundaries
- **Not a medical device:** Uses synthetic anatomical data only; no real patient PHI/PII.
- **No clinical validation or regulatory certification:** Not intended for clinical diagnosis, surgical training certification, or live patient care.
- **No physical hardware actuation:** Does not control real surgical robots or instruments.
- **Not a trained ML model:** Mathematical distance-based risk scoring is explicitly distinguished from machine learning.

## 5. Operating Assumptions & Limitations

- Host backend runs on Linux/Windows/Docker; QNX 8.0 subsystem runs in QEMU x86_64 (or native QNX 8.0 hardware) with QNX SDP 8.0 installed during Phase 2.
- All numeric performance targets (IPC latency, QNX decision latency, jitter) are marked `TBD — TO BE ESTABLISHED THROUGH PHASE-SPECIFIC BENCHMARKING` until Phase 17 benchmarking on QEMU/QNX.
