# SurgiSim-RT Release Checklist (`v2.2.0`)

| Gate | Status | Evidence |
|---|---|---|
| Documentation consistent with `/v1/` routes & Pydantic Settings | **PASS** | `docs/API.md`, `docs/DEPLOYMENT.md`, `.env.example` |
| Unified Version (`2.2.0`) | **PASS** | `backend/main.py`, `frontend/package.json`, `frontend/vite.config.js` |
| Frontend `npm audit --omit=dev` | **PASS (0 vulns)** | `npm audit fix` applied & verified (`Vitest 11/11`, `Vite 693 modules`) |
| Backend `pip_audit` | **PASS WITH DOCUMENTED EXCEPTION** | `python-jose 3.5.0` / `ecdsa 0.19.2` (no upstream fix; `ecdsa` unreachable under `HS256`-only) |
| Static Secret Scan | **PASS (0 leaks)** | Zero secrets/keys in source |
| CycloneDX 1.5 SBOMs | **PASS** | `docs/release/sbom_backend.cdx.json`, `docs/release/sbom_frontend.cdx.json` |
| Project Open-Source License | **PENDING OWNER DECISION** | No `LICENSE` file created without owner authorization |
| Docker Compose Config Validation | **PASS** | `docker compose config -q` |
| Live Docker Build / Daemon Run | **BLOCKED** | Docker Desktop daemon not running on host |
| Native QNX 8.0 / QEMU Execution | **BLOCKED** | QNX SDP 8.0 (`qcc`) and QEMU not installed on host |

**Release Decision:** **HOST-VERIFIED RELEASE CANDIDATE — NATIVE QNX VALIDATION PENDING**
