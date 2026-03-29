import React from 'react'

const RISK_COLORS = {
  safe:     'text-green-600',
  moderate: 'text-yellow-600',
  high:     'text-red-600',
  critical: 'text-red-700',
}
const COMPLIANCE_COLORS = {
  APPROVED: 'text-green-600',
  ADVISORY: 'text-yellow-600',
  FLAGGED:  'text-orange-600',
  BLOCKED:  'text-red-700',
}

export default function StatusBar({ lastResult, loading, actionCount }) {
  return (
    <div className="h-7 flex items-center px-4 gap-3 bg-white border-t border-slate-200 flex-shrink-0 text-xs font-mono">
      <span className="text-slate-400">
        Actions: <span className="text-slate-700 font-medium">{actionCount}</span>
      </span>

      {lastResult && (
        <>
          <span className="text-slate-200 select-none">|</span>
          <span className="text-slate-400">
            Risk:&nbsp;
            <span className={`font-semibold ${RISK_COLORS[lastResult.risk_level] || 'text-slate-600'}`}>
              {lastResult.risk_level?.toUpperCase()}
            </span>
            &nbsp;({(lastResult.risk_score * 100).toFixed(0)}%)
          </span>

          <span className="text-slate-200 select-none">|</span>
          <span className="text-slate-400">
            Compliance:&nbsp;
            <span className={`font-semibold ${COMPLIANCE_COLORS[lastResult.compliance_status] || 'text-slate-600'}`}>
              {lastResult.compliance_status}
            </span>
          </span>

          <span className="text-slate-200 select-none">|</span>
          <span className="text-slate-400">
            Session: <span className="text-slate-600">{lastResult.session_id}</span>
          </span>
        </>
      )}

      <div className="ml-auto flex items-center gap-2">
        {loading ? (
          <span className="text-blue-600 flex items-center gap-1">
            <span className="w-2.5 h-2.5 border border-blue-500 border-t-transparent rounded-full animate-spin" />
            Processing...
          </span>
        ) : (
          <span className="text-slate-400">SurgiSim-3D v1.0 — 7 agents</span>
        )}
      </div>
    </div>
  )
}
