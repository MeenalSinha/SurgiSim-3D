/* global __APP_VERSION__ */
import React from 'react'

const RISK_COLORS = {
  safe:     'text-[#21845A]',
  moderate: 'text-[#C58A28]',
  high:     'text-[#C43D45]',
  critical: 'text-[#8C212A]',
}
const COMPLIANCE_COLORS = {
  APPROVED:    'text-[#21845A]',
  ADVISORY:    'text-[#C58A28]',
  FLAGGED:     'text-[#C58A28]',
  BLOCKED:     'text-[#C43D45]',
  FAIL_CLOSED: 'text-[#C43D45]',
}

export default function StatusBar({ lastResult, loading, actionCount }) {
  const version = typeof __APP_VERSION__ !== 'undefined' ? __APP_VERSION__ : '2.2.0'
  return (
    <footer className="h-7 flex items-center px-4 gap-3 bg-white border-t border-[#E8E5E3] flex-shrink-0 text-xs font-mono">
      <span className="text-[#74747D]">
        Actions: <span className="text-[#25252B] font-semibold">{actionCount}</span>
      </span>

      {lastResult && (
        <>
          <span className="text-[#E8E5E3] select-none">|</span>
          <span className="text-[#74747D]">
            Risk:{' '}
            <span className={`font-semibold ${RISK_COLORS[lastResult.risk_level] || 'text-[#25252B]'}`}>
              {lastResult.risk_level?.toUpperCase()}
            </span>{' '}
            ({(lastResult.risk_score * 100).toFixed(0)}%)
          </span>

          <span className="text-[#E8E5E3] select-none">|</span>
          <span className="text-[#74747D]">
            Decision:{' '}
            <span className={`font-semibold ${COMPLIANCE_COLORS[lastResult.compliance_status] || 'text-[#25252B]'}`}>
              {lastResult.compliance_status}
            </span>
          </span>

          <span className="hidden sm:inline text-[#E8E5E3] select-none">|</span>
          <span className="hidden sm:inline text-[#74747D]">
            Session: <span className="text-[#25252B]">{lastResult.session_id}</span>
          </span>
        </>
      )}

      <div className="ml-auto flex items-center gap-2">
        {loading ? (
          <span className="text-[#762D46] flex items-center gap-1.5">
            <span className="w-2.5 h-2.5 border-2 border-[#762D46] border-t-transparent rounded-full animate-spin" />
            Evaluating...
          </span>
        ) : (
          <span className="text-[#74747D]">SurgiSim-RT v{version} · 7 analytical agents</span>
        )}
      </div>
    </footer>
  )
}
