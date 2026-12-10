# Phase 13 Frontend Tests

## Toolchain & Verification
- **ESLint:** `npm run lint` (`eslint src --ext .js,.jsx`) -> **0 errors** (`task-1079`).
- **Vitest + React Testing Library:** `frontend/src/tests/phase13_workstation.test.jsx` -> **7/7 tests passed** (`Test Files 1 passed (1), Tests 7 passed (7)` in `task-1079`).
  - Note: Under the Windows sandbox, `vitest run` logs a non-fatal `EPERM: operation not permitted, open 'C:\Users\Meenal Sinha\Downloads\package.json'` during parent-directory resolution and exits non-zero after printing `7 passed (7)`. All 7 tests execute and pass inside `jsdom`.
- **Vite Production Build:** `npm run build` (`vite build`) -> **PASS** (`684 modules transformed`, `dist/index.html 0.74 kB`, built in `10.18s` in `task-1083`).

## Covered Test Cases (`phase13_workstation.test.jsx`)
1. `App` renders `LoginView` instead of auto-logging in when unauthenticated (`username` and `password` inputs start empty).
2. `LoginView` validates empty credentials (`role="alert"`) and surfaces server login errors.
3. `getZoneDisplayRadius` maintains exact `1:1` parity (`TD-006`) and rejects invalid radii.
4. `QnxSafetyBanner` renders `ALLOW`, `FLAG`, `BLOCK`, and fail-closed `UNAVAILABLE` banners with policy hash and `correlation_id`.
5. `AuditLog` renders correlation IDs and triggers reconstruction callback (`onInspectCorrelation`).
6. `SessionManager` renders session list, creates sessions, and triggers selection/deletion callbacks.
7. `Header` displays authenticated user role, QNX health status, and logout action.
