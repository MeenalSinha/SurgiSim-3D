# ADR-002: FastAPI as Host Application Gateway

**Status:** ACCEPTED  
**Context:** Existing backend (`backend/main.py`) uses FastAPI + Pydantic v2 + async 7-agent orchestrator.  
**Problem:** Choose the host-side gateway coordinating the 7-agent analytical pipeline, auth, persistence, and QNX bridge.  
**Alternatives:** (1) Replace with Node/Go/C++ host; (2) Retain FastAPI and refactor security, config, and `pydantic` version compatibility.  
**Selected Approach:** Retain FastAPI as host gateway and analytical orchestrator.  
**Reasons:** Async I/O fits concurrent QNX TCP calls + DB transactions; preserves existing 7-agent Python codebase.  
**Consequences & Risks:** Must resolve Phase 0 `pydantic==2.7.1` incompatibility on Python 3.14 (upgrade deps or standardize on Python 3.12).  
**Verification:** `pytest` unit/API suites and Phase 15 integration tests.
