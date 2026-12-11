# SurgiSim-RT: Real-Time Surgical Simulation & Safety Supervision Research Platform

> **Engineering Research Prototype — Synthetic Anatomical Data Only. Not clinically validated and must never control real surgical hardware.**

SurgiSim-RT evolves SurgiSim-3D into a real-time surgical simulation and deterministic safety-supervision platform combining an interactive 3D React/Three.js workstation, a 7-agent Python/FastAPI analytical pipeline, persistent SQLAlchemy/Alembic storage (SQLite WAL & PostgreSQL), RBAC + JWT security, end-to-end correlation observability, and a native C11 QNX 8.0 safety-supervision subsystem (`qnx_supervisor`, `qnx_gateway`, `qnx_monitor`).

**Core Safety Invariant:** Analytical Python agents provide risk/explainability assessments, while the independent deterministic QNX subsystem holds final safety authority (`ALLOW` / `FLAG` / `BLOCK`) and fails closed whenever QNX is unavailable, invalid, or late.

---

## 🌟 Vision

Acting as an "Intelligent Flight Simulator for Surgeons," SurgiSim-3D transforms static patient scans into an interactive, AI-governed workspace. Every action is scrutinized by a specialized council of agents, ensuring maximum patient safety and procedural optimization.

## 🚀 Key Features

- **7-Agent Multi-Agent Loop**: Sequential pipeline for processing, analysis, and auditing.
- **Real-Time 3D Interaction**: Interactive organ visualization using Three.js and React Three Fiber.
- **Smart Risk Profiling**: Distance-weighted anatomical risk scoring powered by patient-specific metrics.
- **Autonomous Compliance**: Hardened safety guardrails (BLOCKED/FLAGGED/APPROVED).
- **Explainable AI (XAI)**: Detailed reasoning chains explaining *why* an action is risky.
- **Audit Traceability**: Immutable session logs persisted to an asynchronous database.
- **Production-Ready Core**: JWT Auth, Rate Limiting, Session Management, and Structured Logging.

---

## 🏗️ Multi-Agent Architecture

The system operates on a coordinated loop where specialized agents pass state through a shared context:

1.  **Input Agent**: Normalizes multi-modal patient data and computes baseline risk.
2.  **Anatomy Agent**: Maps critical anatomical zones (arteries, nerves, ducts).
3.  **Simulation Agent**: Captures precision coordinates from the 3D viewport.
4.  **Risk Analysis Agent**: Performs Euclidean distance-based collision and risk modeling.
5.  **Compliance Agent**: Evaluates actions against a prioritized rule engine.
6.  **Explainability Agent**: Generates human-readable alternatives and reasoning.
7.  **Audit Agent**: Finalizes decision logs for clinical review.

---

## 🛠️ Quick Start

### 🐳 Using Docker (Recommended)
```bash
docker-compose up --build
```
- **Frontend**: [http://localhost](http://localhost)
- **Backend**: [http://localhost:8000](http://localhost:8000)
- **API Docs**: [http://localhost:8000/docs](http://localhost:8000/docs)

### 💻 Manual Setup
For local development, use our automated launcher:
- **Windows**: `start.bat`
- **Linux/Mac**: `chmod +x start.sh && ./start.sh`

---

## 📖 Documentation Index

- [**Setup Guide**](docs/SETUP.md): Detailed installation and configuration instructions.
- [**Architecture Overview**](docs/ARCHITECTURE.md): Deep dive into the agent pipeline and system design.
- [**API Reference**](docs/API.md): Comprehensive documentation for all endpoints.
- [**Deployment Guide**](docs/DEPLOYMENT.md): Production deployment and environment variables.
- [**Contributing**](CONTRIBUTING.md): How to contribute to SurgiSim-3D.

---

## 📂 Project Structure

```text
surgisim-3d/
├── backend/                # FastAPI Application
│   ├── agents/             # The 7-Agent Council
│   ├── api/                # Auth & Auth logic
│   ├── core/               # DB, Logging, & State
│   ├── data/               # Patient & Seeding data
│   └── middleware/         # Security & Tracing
├── frontend/               # React (Vite) Application
│   ├── src/
│   │   ├── components/     # UI & 3D Components
│   │   └── utils/          # API & Helpers
├── docs/                   # Detailed Technical Docs
│   ├── API.md              # Route Reference
│   ├── ARCHITECTURE.md     # Agent Design
│   ├── DEPLOYMENT.md       # Production Guide
│   └── SETUP.md            # Local Installation
├── CHANGELOG.md            # Version History
├── CONTRIBUTING.md         # Guidelines for Devs
└── README.md               # Entry Point
```

---

## 🛡️ Compliance & Safety

SurgiSim-3D implements a tiered compliance system:

| Status | Meaning | Action Taken |
| :--- | :--- | :--- |
| **BLOCKED** | Critical safety violation | Simulation prevents action, highlights risk zone |
| **FLAGGED** | High-risk area | Warning issued, requires confirmation |
| **APPROVED** | Safe corridor | Action logged as standard procedure |

---

## 🧪 Tech Stack

- **Frontend**: React 18, Vite, Three.js, Tailwind CSS, Axios.
- **Backend**: Python 3.11+, FastAPI, Pydantic v2.
- **Database**: Async SQLite (aiosqlite) with SQLAlchemy.
- **DevOps**: Docker, Docker Compose, GitHub Actions.

---

## ⚖️ Disclaimer

SurgiSim-RT (evolved from SurgiSim-3D) is a research prototype designed for architectural demonstration. It uses synthetic anatomical data, mathematical distance-based risk calculations, and deterministic QNX safety supervision. **It is not intended for clinical use, medical training, or actual surgical decision support.**

---

## 🧪 Verification & Release Readiness (`v2.2.0` — Phases 15–20)

- **Overall Readiness:** **HOST-VERIFIED RELEASE CANDIDATE — NATIVE QNX VALIDATION PENDING**
- **Backend Integration & Unit (`pytest -q`)**: `132 passed, 1 skipped` (live PostgreSQL `17.9` verified separately: `1 passed`).
- **Frontend**: ESLint (`0 errors`), Vitest (`11/11`), Vite build (`693 modules`), Playwright E2E (`6/6 passed` against isolated FastAPI + `QNX_TEST_DOUBLE`), `npm audit --omit=dev` (`0` vulnerabilities).
- **Fault Injection (`tests/fault_injection/scenarios`)**: `15/15 passed` (host + `QNX_TEST_DOUBLE`).
- **C11 Native Subsystem (`qnx/`)**: CMake Debug & Release CTest (`4/5 passed, 1 skipped` on Windows host); native QNX SDP 8.0 (`qcc`) / QEMU `x86_64` execution is **BLOCKED** pending toolchain installation.
- **Deployment & Submission**: `docker compose config -q` validated cleanly (live Docker build/up **BLOCKED** while Docker daemon is offline); full submission package in [submission/](file:///c:/Users/Meenal%20Sinha/Downloads/SurgiSim-3D/submission/README_SUBMISSION.md) and release verification in [RELEASE_VERIFICATION.md](file:///c:/Users/Meenal%20Sinha/Downloads/SurgiSim-3D/docs/release/RELEASE_VERIFICATION.md).

---

<p align="center">
  Built with ❤️ by the SurgiSim Engineering Team
</p>
