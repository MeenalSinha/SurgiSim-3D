# ADR-001: Frontend Architecture Retention (React 18 + Vite + Three.js / R3F)

**Status:** ACCEPTED  
**Context:** Phase 0 verified `frontend/` builds cleanly (`vite build` in 10.57s) with React 18, Three.js, `@react-three/fiber`, `@react-three/drei`, and Tailwind CSS.  
**Problem:** Whether to rewrite the frontend or retain and harden it for SurgiSim-RT.  
**Alternatives:** (1) Rewrite in TypeScript/Next.js; (2) Retain React 18 + Vite + R3F and fix Phase 0 defects.  
**Selected Approach:** Retain React 18 + Vite + R3F. Fix hardcoded admin auto-login (`App.jsx`), `ExplanationPanel.jsx` schema mismatch, `OrganViewer.jsx` radius parity, and add QNX safety/fail-closed UI + Vitest/ESLint.  
**Reasons:** Preserves working 3D rendering and avoids unnecessary rewrite risk.  
**Consequences & Risks:** Requires adding Vitest/ESLint in Phase 13; bundle size (>1 MB) should be code-split.  
**Verification:** `npm run build`, `eslint`, `vitest`, and E2E UI verification.
