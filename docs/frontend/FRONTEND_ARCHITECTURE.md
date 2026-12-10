# Frontend Architecture (Phase 13)

## Overview
SurgiSim-RT's frontend is a React 18 + Vite 5 + Three.js (`@react-three/fiber`, `@react-three/drei`) + Tailwind CSS surgical simulation workstation (`frontend/src/`).

## Component Hierarchy
- `App.jsx`: Top-level authentication gate (`LoginView` when unauthenticated; zero auto-login or hardcoded credentials), session state synchronization, organ selection, action simulation dispatch, and fail-closed safety banner binding.
- `LoginView.jsx`: Explicit username/password authentication form (`POST /v1/token`), accessible labels, password visibility toggle, inline validation, and `role="alert"` error feedback.
- `Header.jsx`: Top navigation bar displaying authenticated user identity/role badge (`admin` | `researcher` | `auditor`), `QNX` health indicator (`READY` / `UNAVAILABLE`), active `correlation_id`, session manager trigger, and logout control.
- `SessionManager.jsx`: Modal/drawer for creating, switching, and deleting persistent sessions (`GET /v1/sessions`, `POST /v1/sessions`, `DELETE /v1/sessions/{id}`).
- `QnxSafetyBanner.jsx`: Persistent safety authority banner rendering deterministic QNX decisions (`ALLOW`, `FLAG`, `BLOCK`), policy SHA-256 fingerprint, fail-closed `UNAVAILABLE` warnings, and `correlation_id`.
- `OrganViewer.jsx`: Interactive 3D Three.js viewport rendering synthetic organ meshes, `1:1` risk-parity critical zones (`getZoneDisplayRadius`), and instrument action markers.
- `Sidebar.jsx`, `AgentPipeline.jsx`, `RiskPanel.jsx`, `CompliancePanel.jsx`, `ExplanationPanel.jsx`, `AuditLog.jsx`, `ReportModal.jsx`, `StatusBar.jsx`: Analytical telemetry, explanation contract rendering, correlation-linked audit history, and durable DB-reconstructed report modal.
