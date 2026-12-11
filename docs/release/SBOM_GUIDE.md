# SBOM Generation Guide

CycloneDX 1.5 SBOMs for SurgiSim-RT `v2.2.0` are committed at:
- [sbom_backend.cdx.json](file:///c:/Users/Meenal%20Sinha/Downloads/SurgiSim-3D/docs/release/sbom_backend.cdx.json) (`11` pinned backend packages from `backend/requirements.txt`)
- [sbom_frontend.cdx.json](file:///c:/Users/Meenal%20Sinha/Downloads/SurgiSim-3D/docs/release/sbom_frontend.cdx.json) (`111` production frontend packages from `frontend/package-lock.json`)

CI also regenerates and uploads CycloneDX artifacts on every push/PR via `.github/workflows/security.yml`.
