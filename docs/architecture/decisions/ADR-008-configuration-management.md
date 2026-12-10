# ADR-008: Centralized Typed Configuration Management

**Status:** ACCEPTED  
**Context:** Phase 0 found hardcoded secrets (`JWT_SECRET`, `surgisim_admin`), unused `risk_models.json`, and silent fallbacks on missing JSON files.  
**Problem:** Eliminate hardcoded operational values and fail-open config defaults.  
**Alternatives:** (1) Scatter `os.environ.get()` with defaults; (2) Centralized Pydantic `BaseSettings` + validated JSON/YAML policy bundles at startup.  
**Selected Approach:** Pydantic `BaseSettings` on Host + strict startup schema validator on QNX. Missing mandatory config or secrets halts startup immediately.  
**Reasons:** Satisfies Global Rule 1 and eliminates silent fail-open policy errors.  
**Consequences & Risks:** Local dev requires explicit `.env` setup (documented in `.env.example`).  
**Verification:** Phase 10 negative startup tests (missing secret / missing policy).
