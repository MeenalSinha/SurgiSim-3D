# 3D Coordinate & Geometry Contract (Phase 13)

## `1:1` Risk-Radius Parity (`TD-006` Resolved)
Previously, `OrganViewer.jsx` rendered critical zone spheres at `zone.radius * 0.7`, creating a visual mismatch where an action outside the rendered sphere could still register as inside the backend/QNX risk radius.

## Current Contract (`frontend/src/utils/geometry.js`)
- `getZoneDisplayRadius(zone)` returns `Number(zone.radius)` directly (`1:1` parity with backend `RiskAnalysisAgent` and QNX `safety_engine.c` Euclidean boundary checks).
- `computeEuclideanDistance(a, b)` computes exact 3D Euclidean distance `sqrt(dx^2 + dy^2 + dz^2)` in synthetic millimeter coordinates.
- Invalid/non-positive radii fall back safely to `0`.
- `OrganViewer.jsx` imports and uses `getZoneDisplayRadius(zone)` for both the solid critical zone sphere and its outer wireframe boundary.
