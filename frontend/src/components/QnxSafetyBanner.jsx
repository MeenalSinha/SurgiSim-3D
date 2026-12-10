import React from 'react'

export default function QnxSafetyBanner({ healthData, lastResult }) {
  const qnx = healthData?.qnx_bridge || {}
  const arb = lastResult?.arbitration || null

  const isFailClosed =
    lastResult?.compliance_status === 'FAIL_CLOSED' ||
    arb?.fail_closed_triggered === true
  const isBlocked = lastResult?.compliance_status === 'BLOCKED' || arb?.qnx_outcome === 'BLOCK'
  const isFlagged = lastResult?.compliance_status === 'FLAGGED' || arb?.qnx_outcome === 'FLAG'

  const qnxEnabled = qnx.enabled !== false
  const supHealth = qnx.supervisor_health || (qnxEnabled ? 'UNKNOWN' : 'DISABLED_BY_CONFIG')
  const isOffline =
    qnxEnabled &&
    (!qnx.connected || supHealth === 'UNAVAILABLE' || supHealth === 'FAULT_LATCHED' || supHealth === 'UNKNOWN')

  const bannerStyle = isFailClosed || isOffline
    ? 'bg-red-50 border-red-300 text-red-900'
    : isBlocked
    ? 'bg-red-50 border-red-300 text-red-900'
    : isFlagged
    ? 'bg-amber-50 border-amber-300 text-amber-900'
    : 'bg-emerald-50 border-emerald-200 text-emerald-900'

  const headline = isFailClosed || isOffline
    ? 'QNX SAFETY SUPERVISION UNAVAILABLE — SIMULATED ACTIONS CANNOT BE APPROVED.'
    : isBlocked
    ? 'SIMULATED ACTION BLOCKED BY THE QNX SAFETY SUPERVISOR.'
    : isFlagged
    ? 'SIMULATED ACTION FLAGGED FOR CAUTION BY SAFETY SUPERVISION.'
    : 'QNX SAFETY SUPERVISOR CONNECTED — DETERMINISTIC SUPERVISION ACTIVE.'

  const reasonDetail =
    arb?.arbitration_reason ||
    qnx.last_reason_code ||
    (qnxEnabled ? `Supervisor state: ${supHealth}` : 'QNX bridge disabled by configuration')

  return (
    <div
      role="status"
      aria-live="polite"
      data-testid="qnx-safety-banner"
      className={`px-4 py-2 border-b text-xs flex flex-wrap items-center justify-between gap-2 ${bannerStyle}`}
    >
      <div className="flex items-center gap-2 min-w-0">
        <span
          className={`inline-block w-2 h-2 rounded-full flex-shrink-0 ${
            isFailClosed || isOffline || isBlocked
              ? 'bg-red-600'
              : isFlagged
              ? 'bg-amber-500'
              : 'bg-emerald-600'
          }`}
        />
        <span className="font-bold tracking-tight">{headline}</span>
        <span className="font-mono opacity-80 truncate">({reasonDetail})</span>
      </div>

      <div className="flex items-center gap-3 font-mono text-xs flex-shrink-0">
        <span>Supervisor: {supHealth}</span>
        {qnx.policy_version && <span>Policy: v{qnx.policy_version}</span>}
        {arb?.qnx_telemetry?.processing_duration_ns != null && (
          <span>Latency: {(arb.qnx_telemetry.processing_duration_ns / 1000).toFixed(1)} µs</span>
        )}
      </div>
    </div>
  )
}
