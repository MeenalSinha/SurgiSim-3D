# Frontend Design System (Phase 13)

## Visual & Accessibility Standards
- **Styling:** Tailwind CSS dark-mode workstation palette (`slate-900`/`slate-950` surfaces, high-contrast semantic accents).
- **Deterministic Safety States (`QnxSafetyBanner.jsx`):**
  - `ALLOW`: Emerald accent (`bg-emerald-950/60 border-emerald-500/50`) with explicit `research prototype` disclaimer.
  - `FLAG`: Amber accent (`bg-amber-950/60 border-amber-500/50`) highlighting elevated mathematical risk or advisory policy flag.
  - `BLOCK` / Fail-Closed (`UNAVAILABLE`): Crimson accent (`bg-red-950/80 border-red-500`) with `role="alert"` and non-overridable block banner.
- **Accessibility:**
  - Form inputs carry explicit `<label htmlFor>` associations (`LoginView.jsx`).
  - Dynamic error/block banners expose `role="alert"`.
  - Interactive buttons include descriptive `aria-label` attributes.
- **Linting:** Enforced via ESLint (`eslint@^8.57.1`, `eslint-plugin-react`, `eslint-plugin-react-hooks`) configured in `frontend/.eslintrc.cjs`.
