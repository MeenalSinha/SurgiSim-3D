# Dependency Audit (`v2.2.0`)

## 1. Frontend (`npm audit --omit=dev`)

- Initial scan identified 5 advisories (`axios`, `cross-spawn`, `fflate`, `follow-redirects`, `form-data`).
- Executed `npm audit fix` cleanly and re-verified `npm audit --omit=dev` -> **0 vulnerabilities**.
- Re-verified `npm run lint` (`0` errors), `npm run test` (`11/11` Vitest), and `npm run build` (`693` modules).

## 2. Backend (`pip_audit -r backend/requirements.txt`)

| Package | Version | Advisory ID | Fix Version | Applicability & Mitigation |
|---|---|---|---|---|
| `python-jose` | `3.5.0` | `PYSEC-2026-4298` | None upstream | Used only for `HS256` JWT in `backend/core/security.py` with `jwt_algorithm="HS256"` enforced by Pydantic. Migration to `PyJWT` planned as post-RC hardening. |
| `ecdsa` | `0.19.2` | `PYSEC-2026-1325` | None upstream | Transitive dependency of `python-jose`; ECDSA signing/verification is disabled (`HS256` only). |

*Note:* Dev/test-only npm packages (`vitest`, `esbuild`, `tinypool`, `eslint`) are excluded from production runtime images (`frontend/Dockerfile` builds static assets only).
