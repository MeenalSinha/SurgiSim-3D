# Phase 15 Browser E2E Tests

**Framework:** Playwright (`@playwright/test`) with Chromium 160 (`chromium-1259`)  
**Configuration:** [playwright.config.js](file:///c:/Users/Meenal%20Sinha/Downloads/SurgiSim-3D/frontend/playwright.config.js)  
**Isolated Backend Launcher:** [run_e2e_backend.py](file:///c:/Users/Meenal%20Sinha/Downloads/SurgiSim-3D/frontend/e2e/run_e2e_backend.py) (`http://127.0.0.1:18123`, disposable temp SQLite, `QNX_TEST_DOUBLE`)  
**Frontend Dev Server:** Vite (`http://127.0.0.1:15174`)

## Browser Specifications (`frontend/e2e/`)

| Spec File | Workflows Covered | Latest Status |
|---|---|---|
| [auth.spec.js](file:///c:/Users/Meenal%20Sinha/Downloads/SurgiSim-3D/frontend/e2e/auth.spec.js) | Explicit login required, invalid credential rejection, session reload persistence, logout clearing | **PASS** |
| [sessions.spec.js](file:///c:/Users/Meenal%20Sinha/Downloads/SurgiSim-3D/frontend/e2e/sessions.spec.js) | Session creation, organ selection (`brain`), cross-user isolation (`researcher_b` receives 403) | **PASS** |
| [simulation.spec.js](file:///c:/Users/Meenal%20Sinha/Downloads/SurgiSim-3D/frontend/e2e/simulation.spec.js) | Blocked action (`BLOCKED`, `qnx_outcome=BLOCK`), reload persistence, Post-Simulation Report QNX summary | **PASS** |
| [qnx-safety.spec.js](file:///c:/Users/Meenal%20Sinha/Downloads/SurgiSim-3D/frontend/e2e/qnx-safety.spec.js) | QNX Safety Banner fail-closed presentation when `/v1/health` reports QNX unavailable | **PASS** |
| [audit.spec.js](file:///c:/Users/Meenal%20Sinha/Downloads/SurgiSim-3D/frontend/e2e/audit.spec.js) | Admin System Health diagnostics and System & Security Events table | **PASS** |
| [failure-states.spec.js](file:///c:/Users/Meenal%20Sinha/Downloads/SurgiSim-3D/frontend/e2e/failure-states.spec.js) | 503 health outage handling and failed `/v1/organs` catalog disabling session creation | **PASS** |

## Latest Run Result

- `npx playwright test --reporter=list`: **6 passed (10.4s)**.
