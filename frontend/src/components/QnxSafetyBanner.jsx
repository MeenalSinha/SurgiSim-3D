import React from 'react'

export default function QnxSafetyBanner({ healthData, lastResult }) {
  const qnx = healthData?.qnx_bridge || {}
  const arb = lastResult?.arbitration || null

  const isFailClosed =
    lastResult?.compliance_status === 'FAIL_CLOSED' ||
    arb?.fail_closed_triggered === true
  const isBlocked = lastResult?.compliance_status === 'BLOCKED' || arb?.qnx_outcome === 'BLOCK'
  const isFlagged = lastResult?.compliance_status === 'FLAGGED' || arb?.qnx_outcome === 'FLAG'

  const qnxEnabled = qnx.enabled === true
  const rawSupHealth = qnx.supervisor_health || (qnxEnabled ? 'UNKNOWN' : 'DISABLED_BY_CONFIG')
  const isFaultLatched = qnxEnabled && rawSupHealth === 'FAULT_LATCHED'
  const isDegraded = qnxEnabled && rawSupHealth === 'DEGRADED'
  const isOffline =
    qnxEnabled &&
    (!qnx.connected || rawSupHealth === 'UNAVAILABLE' || rawSupHealth === 'DISCONNECTED' || rawSupHealth === 'UNKNOWN')
  const isDisabled = !qnxEnabled || rawSupHealth === 'DISABLED_BY_CONFIG'

  let stateCode = 'HEALTHY'
  let bannerStyle = 'bg-emerald-50 border-emerald-200 text-emerald-900'
  let dotStyle = 'bg-emerald-600'
  let headline = 'QNX SAFETY SUPERVISOR CONNECTED — DETERMINISTIC SUPERVISION ACTIVE.'
  let role = 'status'

  if (isFailClosed || isFaultLatched || isOffline) {
    stateCode = isFaultLatched ? 'FAULT_LATCHED' : isFailClosed ? 'FAIL_CLOSED' : 'UNAVAILABLE'
    bannerStyle = 'bg-red-50 border-red-300 text-red-900'
    dotStyle = 'bg-red-600'
    headline = isFaultLatched
      ? 'QNX WATCHDOG FAULT LATCHED — SIMULATED ACTIONS INHIBITED.'
      : 'QNX SAFETY SUPERVISION UNAVAILABLE — SIMULATED ACTIONS CANNOT BE APPROVED.'
    role = 'alert'
  } else if (isBlocked) {
    stateCode = 'BLOCK'
    bannerStyle = 'bg-red-50 border-red-300 text-red-900'
    dotStyle = 'bg-red-600'
    headline = 'SIMULATED ACTION BLOCKED BY THE QNX SAFETY SUPERVISOR.'
    role = 'alert'
  } else if (isFlagged) {
    stateCode = 'FLAG'
    bannerStyle = 'bg-amber-50 border-amber-300 text-amber-900'
    dotStyle = 'bg-amber-500'
    headline = 'SIMULATED ACTION FLAGGED FOR CAUTION BY SAFETY SUPERVISION.'
  } else if (isDisabled) {
    stateCode = 'DISABLED_BY_CONFIG'
    bannerStyle = 'bg-slate-100 border-slate-300 text-slate-800'
    dotStyle = 'bg-slate-500'
    headline = 'QNX SAFETY BRIDGE DISABLED BY CONFIGURATION — DETERMINISTIC QNX SUPERVISION INACTIVE.'
  } else if (isDegraded) {
    stateCode = 'DEGRADED'
    bannerStyle = 'bg-amber-50 border-amber-300 text-amber-900'
    dotStyle = 'bg-amber-500'
    headline = 'QNX SAFETY SUPERVISOR DEGRADED — SUPERVISION CAPACITY REDUCED.'
  }

  const reasonDetail =
    arb?.arbitration_reason ||
    qnx.last_reason_code ||
    (isDisabled ? 'Development/unsupervised mode (qnx_bridge_enabled=false)' : `Supervisor state: ${rawSupHealth}`)

  return (
    <div
      role={role}
      aria-live="polite"
      data-testid="qnx-safety-banner"
      data-qnx-state={stateCode}
      className={`px-4 py-2 border-b text-xs flex flex-wrap items-center justify-between gap-2 ${bannerStyle}`}
    >
      <div className="flex items-center gap-2 min-w-0">
        <span className={`inline-block w-2 h-2 rounded-full flex-shrink-0 ${dotStyle}`} />
        <span className="font-bold tracking-tight">{headline}</span>
        <span className="font-mono opacity-80 truncate">({reasonDetail})</span>
      </div>

      <div className="flex items-center gap-3 font-mono text-xs flex-shrink-0">
        <span>Supervisor: {rawSupHealth}</span>
        {qnx.policy_version && <span>Policy: v{qnx.policy_version}</span>}
        {arb?.qnx_telemetry?.processing_duration_ns != null && (
          <span>Latency: {(arb.qnx_telemetry.processing_duration_ns / 1000).toFixed(1)} µs</span>
        )}
      </div>
    </div>
  )
}
