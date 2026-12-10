# Build and Deployment Architecture — SurgiSim-RT

**Project:** SurgiSim-RT  
**Date:** 2026-12-10

---

## 1. Environments & Toolchain Reality

Per Phase 0 verification:
- **Host Python:** `Python 3.12` (Docker) / `Python 3.14` (local Windows). `backend/requirements.txt` must be updated in Phase 9/10 to use `pydantic` & `fastapi` versions with pre-built wheels for the target Python, or local dev must use a `Python 3.12` toolchain.
- **QNX SDP 8.0:** Proprietary licensed toolchain (`qcc`, `q++`, `mkqnximage`) + `qemu-system-x86_64`. Not available on standard public GitHub-hosted runners without a licensed self-hosted runner or QNX container.

---

## 2. Local & Containerized Topology

```mermaid
flowchart LR
    Dev["Developer Workstation"] --> FE["Frontend (Vite / Nginx :80 / :5173)"]
    Dev --> BE["FastAPI Backend (:8000)"]
    BE --> PG[("PostgreSQL 16 (:5432) / SQLite WAL")]
    BE <-->|"TCP/TLS Framed IPC"| QEMU["QEMU x86_64 Running QNX 8.0 IFS<br/>(qnx_gateway + qnx_supervisor + qnx_monitor)"]
```

- **Docker Compose Services (Target):**
  - `postgres`: PostgreSQL 16 with healthcheck (`pg_isready`).
  - `backend`: Python 3.12-slim, non-root `appuser`, healthcheck against `/v1/health` using Python `urllib` (fixing Phase 0's broken `curl /health` check).
  - `frontend`: Node 20 build -> Nginx Alpine serving static bundle + optional `/api` reverse proxy.
- **QNX Build & QEMU Execution:**
  - Cross-compiled via `qcc`/`q++` (`Makefile` / CMake toolchain file) using `$QNX_HOST` and `$QNX_TARGET`.
  - Packaged into QNX 8.0 IFS image via `mkqnximage` and booted in `qemu-system-x86_64` with virtio-net port forwarding to `QNX_GATEWAY_PORT`.

---

## 3. CI/CD Pipeline Split (GitHub Actions)

1. **Standard GitHub-Hosted Runners (`ubuntu-latest`):**
   - Python lint (`ruff`/`flake8`), `pytest` unit & API tests (with explicitly labeled QNX test double), Alembic migration check.
   - Frontend `npm ci`, `eslint`, `vitest`, `npm run build`.
   - Docker image build & Trivy/container scan.
2. **Self-Hosted QNX Runner (or Manual/Gated Release Stage with QNX SDP 8.0 License):**
   - Native QNX C/C++ build (`qcc`/`q++`), QNX unit tests, QEMU x86_64 boot, host-to-QEMU integration & fault-injection tests, and Phase 17 benchmarks.
   - Never fabricate QNX build/test passes on standard runners without QNX SDP 8.0.
