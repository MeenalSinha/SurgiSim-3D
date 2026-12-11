# Security Scanning Architecture

Automated scanning via `.github/workflows/security.yml` and `container-build.yml`:
1. **Secrets:** Gitleaks full-history scan.
2. **Python:** `pip-audit -r backend/requirements.txt` + CycloneDX SBOM (`cyclonedx-py`).
3. **Node:** `npm audit --omit=dev --audit-level=high` (`frontend/package-lock.json`).
4. **Containers & Filesystem:** Trivy `CRITICAL,HIGH` scans.
