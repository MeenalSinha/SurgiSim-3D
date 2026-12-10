# Phase 0 Hardcoded Configuration Audit

**Project:** SurgiSim-RT (Baseline: SurgiSim-3D)  
**Date:** 2026-12-10  
**Scope:** Backend Python source, JSON data files, Frontend React/Vite source, Docker & startup scripts, Tests.

---

## 1. Hardcoded Configuration Inventory

| Value or setting | File | Current usage | Risk | Recommended configuration source |
|---|---|---|---|---|
| `JWT_SECRET` fallback `"9f83a6b8..."` | `backend/core/security.py:13` | Used as HMAC-SHA256 signing key when `JWT_SECRET` env var is unset and `ENV != "production"`. | **CRITICAL**: Predictable static secret committed to Git; allows forging valid JWTs in any non-`ENV=production` deployment. | Mandatory env var (`JWT_SECRET`) via Pydantic `BaseSettings`; fail startup if missing in all modes (or generate ephemeral CSPRNG secret only in explicit test harness). |
| `INITIAL_ADMIN_PASSWORD` fallback `"surgisim_admin"` | `backend/core/seeding.py:13` | Seeds `admin` user in SQLite if `admin` does not exist. | **CRITICAL**: Default administrative credential in source code. | Mandatory env var / secret file for initial bootstrap, or interactive/CLI one-time provisioning; fail if unset. |
| Frontend fallback credentials `'admin'` / `'surgisim_admin'` | `frontend/src/App.jsx:36-37` | `VITE_DEMO_USER \|\| 'admin'` and `VITE_DEMO_PASS \|\| 'surgisim_admin'` sent automatically on mount to `/v1/token`. | **CRITICAL**: Embeds admin credentials into client JS bundle and auto-authenticates every visitor as `admin`. | Remove auto-admin login; implement interactive login UI or unprivileged read-only demo role without hardcoded passwords. |
| `ACCESS_TOKEN_EXPIRE_MINUTES = 60` | `backend/core/security.py:16` | Hardcoded JWT TTL. | **MEDIUM**: Cannot tune token lifetime per environment without code change. | `AUTH_TOKEN_EXPIRE_MINUTES` in centralized Pydantic settings. |
| `ALGORITHM = "HS256"` | `backend/core/security.py:15` | Hardcoded JWT algorithm. | **LOW**: Should be configurable if asymmetric keys (`RS256`/`EdDSA`) are adopted. | `AUTH_JWT_ALGORITHM` in centralized settings. |
| `DB_PATH` default `"surgisim.db"` | `backend/core/database.py:8` | Relative path fallback if `DB_PATH` env var is unset. | **MEDIUM**: Depends on process working directory (`cwd`); breaks if launched from repo root vs `backend/`. | Validated `DATABASE_URL` / `DB_PATH` in centralized settings. |
| `CORS_ORIGINS` default `"http://localhost:5173,http://localhost:3000,http://localhost"` | `backend/main.py:95` | Inline fallback list in `CORSMiddleware`. | **MEDIUM**: Implicitly trusts localhost origins if `CORS_ORIGINS` is omitted. | Explicit `CORS_ORIGINS` list in centralized settings; empty/deny-by-default in production. |
| `DEMO_DATA_PATH = "data/demo_patient.json"` | `backend/main.py:40` | Relative path; silently falls back to `{}` if missing (`lines 41-45`). | **MEDIUM**: Silent failure if `cwd` is not `backend/`. | Validated `DATA_DIR` / `DEMO_PATIENT_FILE` path in settings; fail loudly if missing. |
| `guidelines_path = "data/clinical_guidelines.json"` | `backend/agents/input_agent.py:14`, `backend/agents/risk_agent.py:28` | Relative path; silently returns `{}` if missing. | **HIGH**: `InputAgent` crashes with `KeyError: 'base_risk_multiplier'` (`line 64`) if file is missing. | Injected config/data loader with startup schema validation. |
| `library_path = "data/anatomy_library.json"` | `backend/agents/anatomy_agent.py:15` | Relative path; silently returns `{}` if missing. | **HIGH**: Produces empty `critical_zones` (false safe). | Injected validated config; fail startup if anatomy library is missing or invalid. |
| `rules_path = "data/compliance_rules.json"` | `backend/agents/compliance_agent.py:19` | Relative path; silently sets `_rules = []` if missing. | **CRITICAL**: Missing rules file causes all actions to hit `CR-DEFAULT` (`APPROVED`)! | Mandatory validated policy file; fail-closed if missing or empty. |
| `templates_path = "data/explainability_templates.json"` | `backend/agents/explainability_agent.py:14` | Relative path; silently falls back to empty dicts. | **LOW**: Degrades explanation quality silently. | Centralized config path + startup validation. |
| `risk_models.json` unused; weights & thresholds hardcoded | `backend/agents/risk_agent.py:30-34, 53-68` | `_feature_weights` (`0.65, 0.20, 0.15`), `CRITICALITY_WEIGHTS`, `RISK_THRESHOLDS`, `BASELINE_CAP = 0.12`, influence cap `1.5`, secondary cap `0.08`, sigmoid steepness `-10` / `0.5` all hardcoded in Python despite `backend/data/risk_models.json` existing. | **HIGH**: Changing `risk_models.json` has zero effect; model parameters are not versioned or externally configurable. | Load and validate `risk_models.json` via Pydantic model at startup; record `model_version` and hash. |
| `InputAgent` age thresholds (`>65 -> 0.2`, `>50 -> 0.1`) & default comorbidity weight `0.05` | `backend/agents/input_agent.py:42, 46-50` | Hardcoded clinical risk modifiers. | **MEDIUM**: Clinical parameters buried in code. | Move to `clinical_guidelines.json` with schema validation. |
| `ComplianceGuardrailAgent` numeric thresholds (`0.85`, `0.4`, `0.55`, `0.6`, `0.20`) | `backend/agents/compliance_agent.py:48-70` | Hardcoded inside `_r002`–`_r007` Python methods while metadata lives in `compliance_rules.json`. | **HIGH**: Thresholds in `compliance_rules.json` message strings (e.g., `0.85`) can drift from Python method logic; cannot be shared with QNX supervisor. | Parameterize rule conditions declaratively in versioned policy JSON/YAML shared with QNX. |
| `SimulationAgent` force vectors (`[0.0, -1.2, 0.05]`, `0.5`, `-0.2`) | `backend/agents/simulation_agent.py:27-36` | Hardcoded physics/force constants per action type. | **LOW**: Non-configurable instrument physics. | Move to instrument/simulation configuration file. |
| `SimulateRequest` coordinate bounds `[-10.0, 10.0]` & action types | `backend/main.py:127-130` | Hardcoded Field bounds and regex. | **MEDIUM**: Bounds should align with organ coordinate frame configuration. | Centralized simulation bounds config (protocol/frame spec). |
| `MAX_CALLS_PER_WINDOW = 60`, `WINDOW_SECONDS = 60` | `backend/middleware/rate_limit.py:15-16` | Hardcoded rate limit despite `docs/DEPLOYMENT.md` claiming `RATE_LIMIT` env var exists. | **MEDIUM**: Misleading docs; cannot tune rate limits without code edit. | `RATE_LIMIT_MAX_CALLS`, `RATE_LIMIT_WINDOW_SECONDS` in settings. |
| `InMemorySessionStore(max_sessions=1000)` | `backend/core/session_store.py:43` | Hardcoded FIFO cap (though `SQLiteSessionStore` is currently default). | **LOW**: Unconfigurable if in-memory store is selected. | `SESSION_MAX_IN_MEMORY` in settings. |
| `uvicorn.run(..., host="0.0.0.0", port=8000)` | `backend/main.py:229`, `backend/Dockerfile:19` | Hardcoded bind host/port and `--workers 1`. | **LOW**: `.env.example` defines `HOST`, `PORT`, `WORKERS`, which `main.py` ignores. | Read from centralized settings / entrypoint script. |
| `VITE_API_URL \|\| 'http://localhost:8000'` & `timeout: 15000` | `frontend/src/utils/api.js:4, 8` | Hardcoded fallback API URL and 15s HTTP timeout. | **MEDIUM**: Fallback to `localhost:8000` in production build if `VITE_API_URL` is unset. | Require `VITE_API_URL` (or `/api` reverse-proxy path) at build/runtime; externalize timeout. |
| `vite.config.js` proxy target `http://localhost:8000` | `frontend/vite.config.js:10` | Hardcoded dev proxy target (unused by `api.js` which calls `localhost:8000` directly). | **LOW**: Dead/inconsistent proxy config. | Align `VITE_API_URL` and Vite proxy via `.env`. |
| `OrganViewer.jsx` hardcoded 3D organ meshes & camera `[0, 0.5, 3.8]` | `frontend/src/components/OrganViewer.jsx:53-122, 297` | Organ geometry scaling (`1.4, 0.72, 1.05` for liver; `0.65, 1.1, 0.55` for kidney) and zone visual radius (`zone.radius * 0.75`) hardcoded in JSX, ignoring `anatomyModel.dimensions`. | **HIGH**: Visual 3D mesh and zone spheres (`0.75 * radius`) do not match backend `anatomy_library.json` dimensions or `patient_adjusted_radius`! | Drive mesh scaling and zone radii directly from `anatomyModel` returned by backend. |
| `RiskGauge` thresholds (`75, 50, 20`) | `frontend/src/components/RiskPanel.jsx:6-8` | Hardcoded UI color thresholds. | **LOW**: Should align with backend `risk_models.json` thresholds. | Derive from backend metadata or shared config. |

---

## 2. Legitimate Constants vs. Inappropriate Configuration Literals

- **Legitimate Protocol / Mathematical Constants:**
  - `ALGORITHM` / JWT claim keys (`"sub"`, `"exp"`), HTTP header names (`"X-Request-ID"`, `"Authorization"`, `"Retry-After"`).
  - Standard mathematical constants (e.g., `2 * Math.PI` in `RiskGauge`, Euclidean distance formula).
- **Inappropriate Configuration Literals (Must Be Externalized in Phase 2+):**
  - All secrets/credentials (`JWT_SECRET` fallback, `surgisim_admin` password).
  - Risk weights, thresholds, comorbidity weights, anatomical dimensions/zones, compliance rule thresholds, timeouts, rate limits, file paths, and host/port bindings.
