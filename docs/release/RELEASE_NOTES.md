# Release Notes — SurgiSim-RT `v2.2.0`

**Release Classification:** Host-Verified Release Candidate (Native QNX 8.0 / QEMU Validation Pending)  
**Research Boundary:** SurgiSim-RT is an engineering research prototype using synthetic anatomical data and deterministic safety rules. It is not a clinically validated or certified medical device.

## Highlights

- **Phases 15–17 Verification:** Backend integration suite (`backend/tests/integration/`), Playwright Chromium E2E (`frontend/e2e/`), 15 automated fault-injection scenarios (`tests/fault_injection/`), and host preliminary benchmarks (`benchmarks/`).
- **Phase 18 Deployment & CI/CD:** Production `docker-compose.yml` (`postgres:17.2-alpine`, `migrate`, `backend`, `frontend` Nginx `/api/` reverse proxy), hardened Dockerfiles, `.dockerignore`s, `.env.example`, QEMU lifecycle scripts, and 5 GitHub Actions workflows (`.github/workflows/`).
- **Phase 19 Security & Release:** Unified `v2.2.0` versioning, updated `/v1/` API & deployment docs, `npm audit --omit=dev` (`0` vulnerabilities), `pip_audit` analysis, and CycloneDX 1.5 SBOMs.
- **Phase 20 Hackathon Submission:** Complete submission package under `submission/`.
