# Third-Party Notices & Licensing Status (`v2.2.0`)

## Project License Status

- **Unresolved Owner Decision:** This repository does not currently include a project-level `LICENSE` file. An open-source license has intentionally **not** been chosen without explicit authorization from the project owner.
- **QNX SDP 8.0:** Proprietary software licensed separately by BlackBerry QNX. No proprietary QNX SDK binaries, headers, or license keys are distributed in this repository.

## Third-Party Runtime Dependencies

- **Backend (Python):** FastAPI, Uvicorn, Pydantic, Pydantic-Settings, SQLAlchemy, Alembic, aiosqlite, asyncpg, passlib, python-jose, httpx (MIT / BSD / Apache-2.0 compatible licenses; see `docs/release/sbom_backend.cdx.json`).
- **Frontend (JavaScript):** React, React-DOM, Three.js, `@react-three/fiber`, `@react-three/drei`, Axios, Tailwind CSS, Lucide-React (MIT licenses; see `docs/release/sbom_frontend.cdx.json`).
- **Anatomical Data:** Synthetic procedural coordinates (`backend/data/anatomy_library.json`).
