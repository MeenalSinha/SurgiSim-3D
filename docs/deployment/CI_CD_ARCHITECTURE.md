# CI/CD Architecture (`.github/workflows/`)

| Workflow | Trigger | Runner | Scope |
|---|---|---|---|
| `ci.yml` | Push / PR to `main` | `ubuntu-24.04` | Python + PostgreSQL 17, Fault Injection, Frontend + Playwright E2E, C11 Debug/Release, Compose check |
| `security.yml` | Push / PR / Weekly | `ubuntu-24.04` | Gitleaks, `pip-audit`, `npm audit`, Trivy FS scan, CycloneDX SBOM |
| `container-build.yml` | Push / PR | `ubuntu-24.04` | Docker image builds + Trivy image scans |
| `qnx-native.yml` | `workflow_dispatch` | `[self-hosted, qnx80]` | Licensed QNX SDP 8.0 cross-compile, QEMU boot, native IPC/tests |
| `release.yml` | Tag `v*.*.*` / Manual | `ubuntu-24.04` (`release` env) | Clean `git archive` tarball + `SHA256SUMS.txt` |
