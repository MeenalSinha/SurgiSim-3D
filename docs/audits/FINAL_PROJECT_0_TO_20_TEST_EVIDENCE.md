# Final Project Test Evidence (Phases 0–20)

**Project:** SurgiSim-RT (`v2.2.0`)  
**Host Environment:** Windows 11 (`10.0.26300`, AMD64), Python `3.14.2`, Node `v22.19.0`, npm `11.6.0`, MSVC `19.50.35728.0`  
**Audit Date:** 2026-12-11

| Verification Area | Exact Command / Scope | Passed | Failed | Skipped | Blocked | Exit Code / Notes |
|---|---|---:|---:|---:|---:|---|
| **Backend Unit & Integration** | `cd backend && python -m pytest -q` | 134 | 0 | 1 | 0 | Exit `0` (`13.65s`); includes `FINAL-P18-001` regression tests; PG skipped without env var |
| **PostgreSQL 17.9 Live** | `python -m pytest tests/test_phase11_postgresql.py -v` (with `SURGISIM_PG_TEST_URL`) | 1 | 0 | 0 | 0 | Verified against local PostgreSQL `17.9` (and CI `postgres:17.2-alpine`) |
| **Frontend ESLint** | `cd frontend && npm run lint` | 1 (suite) | 0 | 0 | 0 | Exit `0` (`0` errors) |
| **Frontend Vitest** | `cd frontend && npm run test` | 11 | 0 | 0 | 0 | Exit `0` (`1` test file, `223ms`, `e2e/` excluded) |
| **Frontend Production Build** | `cd frontend && npm run build` | 1 (build) | 0 | 0 | 0 | Exit `0` (`693` modules transformed in `5.56s`) |
| **Playwright E2E** | `cd frontend && npx playwright test --reporter=list` | 6 | 0 | 0 | 0 | `11.0s` against isolated FastAPI `:18123` + Vite `:15174` + `QNX_TEST_DOUBLE` |
| **Fault Injection (Phase 16)** | `python -m pytest tests/fault_injection/scenarios -v` | 15 | 0 | 0 | 1 (Native QNX) | Exit `0` (`4.05s`); host + C11 + `QNX_TEST_DOUBLE` |
| **Native C Debug** | `cmake -S qnx -B qnx/build-debug -DCMAKE_BUILD_TYPE=Debug && ctest` | 4 | 0 | 1 | 0 | Exit `0` (`0.79s`); `test_qnx_ipc` skipped (`exit 77`) |
| **Native C Release** | `cmake -S qnx -B qnx/build-release -DCMAKE_BUILD_TYPE=Release && ctest` | 4 | 0 | 1 | 0 | Exit `0` (`0.58s`); `test_qnx_ipc` skipped (`exit 77`) |
| **Docker Compose Validation** | `docker compose config -q` (with reserved password chars) | 1 | 0 | 0 | 0 | Exit `0` (`COMPOSE_CONFIG_OK`) |
| **Live Docker Deployment** | `docker compose up -d --build` (local Windows host) | 0 | 0 | 0 | 1 | **BLOCKED**: Docker Desktop Linux Engine daemon offline (`npipe` unavailable) |
| **Security Scans** | `npm audit --omit=dev` + `pip_audit` + static secret scan | 2 | 0 | 0 | 0 | `npm audit`: `0` vulns; `pip_audit`: `3` advisories (`python-jose`/`ecdsa`, mitigated); `0` secrets |
| **GitHub Actions (Remote CI)** | Commit `681852c` / `599ef04` (`ubuntu-24.04`) | 6 jobs | 0 | 0 | 1 (`qnx-native.yml`) | `Container Build`, `Security & SBOM`, `C11`, `Backend+PG17`, `Compose`, `Frontend` |
| **QNX Cross-Compilation** | `qcc`, `q++`, `qnx_x86_64.cmake` | 0 | 0 | 0 | 1 | **BLOCKED**: QNX SDP 8.0 not installed |
| **QNX QEMU Execution** | `mkqnximage --run` / `qemu-system-x86_64` | 0 | 0 | 0 | 1 | **BLOCKED**: QNX SDP 8.0 / QEMU not installed |
| **Native QNX Benchmarks** | `NFR-004`, `NFR-005`, `NFR-007` | 0 | 0 | 0 | 1 | **BLOCKED** (`TBD`); host preliminary baselines verified separately (`0` errors) |
| **Submission Assets & Links** | Link checker (`0` `file:///`, `0` broken) + clean archive compile | 2 | 0 | 0 | 1 (Rendered MP4/PPTX) | `62` links normalized; `login.png`/`workstation.png` verified |
