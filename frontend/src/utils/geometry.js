/**
 * Shared 3D geometry helpers ensuring parity with backend RiskAnalysisAgent
 * and QNX safety_engine coordinate contracts (TD-006 resolved).
 */

export const COORDINATE_FRAME = 'organ_local_cartesian'
export const COORDINATE_BOUNDS = { min: -10.0, max: 10.0 }

export function getZoneDisplayRadius(zone) {
  if (!zone || typeof zone !== 'object') return 0
  const raw = zone.patient_adjusted_radius ?? zone.radius ?? 0
  const num = Number(raw)
  return Number.isFinite(num) && num > 0 ? num : 0
}

export function getOrganDimensions(anatomyModel) {
  const dims = anatomyModel?.dimensions || {}
  return {
    width: Number.isFinite(Number(dims.width)) ? Number(dims.width) : 2.8,
    height: Number.isFinite(Number(dims.height)) ? Number(dims.height) : 1.44,
    depth: Number.isFinite(Number(dims.depth)) ? Number(dims.depth) : 2.1,
  }
}

export function formatPoint3D(pt) {
  if (!pt || !Number.isFinite(pt.x) || !Number.isFinite(pt.y) || !Number.isFinite(pt.z)) {
    return null
  }
  return {
    x: parseFloat(pt.x.toFixed(4)),
    y: parseFloat(pt.y.toFixed(4)),
    z: parseFloat(pt.z.toFixed(4)),
  }
}
