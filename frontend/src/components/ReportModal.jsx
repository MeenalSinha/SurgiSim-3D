import React, { useEffect } from 'react'

function StatCard({ label, value, variant }) {
  const bg =
    variant === 'danger'  ? 'bg-[#C43D45]/10 border-[#C43D45]/30' :
    variant === 'warning' ? 'bg-[#C58A28]/10 border-[#C58A28]/30' :
    variant === 'success' ? 'bg-[#21845A]/10 border-[#21845A]/30' :
                            'bg-[#FAF9F7] border-[#E8E5E3]'
  return (
    <div className={`rounded-lg border p-3 ${bg}`}>
      <p className="text-xs text-[#74747D] mb-1">{label}</p>
      <p className="text-2xl font-bold font-mono text-[#25252B]">{value ?? '—'}</p>
    </div>
  )
}

export default function ReportModal({ report, onClose }) {
  // Close on Escape
  useEffect(() => {
    const handler = (e) => { if (e.key === 'Escape') onClose() }
    window.addEventListener('keydown', handler)
    return () => window.removeEventListener('keydown', handler)
  }, [onClose])

  if (!report) return null

  const summary = report.summary || {}
  const avgRisk = typeof summary.average_risk_score === 'number'
    ? `${(summary.average_risk_score * 100).toFixed(0)}%` : '—'
  const peakRisk = typeof summary.peak_risk_score === 'number'
    ? `${(summary.peak_risk_score * 100).toFixed(0)}%` : '—'
  const violationRate = typeof summary.compliance_violation_rate === 'number'
    ? `${(summary.compliance_violation_rate * 100).toFixed(0)}%` : '—'

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black bg-opacity-25"
      onClick={(e) => { if (e.target === e.currentTarget) onClose() }}
    >
      <div className="bg-white border border-slate-200 rounded-xl shadow-2xl w-[620px] max-h-[88vh] flex flex-col">

        {/* Header */}
        <div className="flex items-center justify-between px-5 py-4 border-b border-slate-200 flex-shrink-0">
          <div>
            <h2 className="text-base font-bold text-slate-900">Post-Simulation Report</h2>
            <p className="text-xs text-slate-400 font-mono mt-0.5">
              Session {report.session_id} &mdash; {report.patient_id} &mdash; {report.organ?.toUpperCase() || '—'}
            </p>
          </div>
          <button
            onClick={onClose}
            className="w-7 h-7 flex items-center justify-center text-slate-400 hover:text-slate-700 rounded hover:bg-slate-100 transition-colors"
            aria-label="Close"
          >
            <svg width="14" height="14" viewBox="0 0 14 14" fill="none">
              <path d="M2 2l10 10M12 2L2 12" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round"/>
            </svg>
          </button>
        </div>

        {/* Body */}
        <div className="flex-1 overflow-y-auto p-5 space-y-5">

          {/* Key metrics */}
          <div className="grid grid-cols-3 gap-3">
            <StatCard label="Total Actions"     value={report.total_actions}          variant="neutral" />
            <StatCard label="High-Risk Actions" value={report.high_risk_actions}
              variant={report.high_risk_actions > 0 ? 'warning' : 'success'} />
            <StatCard label="Blocked Actions"   value={report.compliance_violations}
              variant={report.compliance_violations > 0 ? 'danger' : 'success'} />
          </div>

          {/* Stats table */}
          {summary.total_actions > 0 && (
            <div className="bg-slate-50 rounded-lg border border-slate-200 p-4">
              <p className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-3">
                Session Statistics
              </p>
              <div className="grid grid-cols-2 gap-y-2 gap-x-8">
                {[
                  ['Actions Approved', summary.actions_approved ?? '—'],
                  ['Actions Flagged',  summary.actions_flagged  ?? '—'],
                  ['Actions Blocked',  summary.actions_blocked  ?? '—'],
                  ['Violation Rate',   violationRate],
                  ['Average Risk',     avgRisk],
                  ['Peak Risk',        peakRisk],
                ].map(([label, val]) => (
                  <div key={label} className="flex justify-between">
                    <span className="text-xs text-slate-500">{label}</span>
                    <span className="text-xs font-mono font-medium text-slate-700">{val}</span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* QNX Safety Supervision Summary */}
          {report.qnx_summary && (
            <div className="bg-slate-50 rounded-lg border border-slate-200 p-4">
              <p className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-3">
                QNX Supervision Summary ({report.data_source || 'database'})
              </p>
              <div className="grid grid-cols-2 gap-y-2 gap-x-8">
                {[
                  ['Supervisor Health', report.qnx_summary.supervisor_health ?? 'UNKNOWN'],
                  ['Policy Version', report.qnx_summary.policy_version ?? 'unavailable'],
                  ['QNX ALLOW', report.qnx_summary.allow_count ?? 0],
                  ['QNX BLOCK', report.qnx_summary.block_count ?? 0],
                  ['Comm Failures', report.qnx_summary.communication_failures ?? 0],
                  ['Deadline Misses', report.qnx_summary.deadline_misses ?? 0],
                  ['Missing Telemetry', report.qnx_summary.telemetry_missing_count ?? 0],
                ].map(([label, val]) => (
                  <div key={label} className="flex justify-between">
                    <span className="text-xs text-slate-500">{label}</span>
                    <span className="text-xs font-mono font-medium text-slate-700">{val}</span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Safety assessment */}
          {summary.safety_summary && (
            <div className={`rounded-lg border p-3 ${
              summary.safety_summary.startsWith('POOR')     ? 'bg-red-50 border-red-200' :
              summary.safety_summary.startsWith('MARGINAL') ? 'bg-orange-50 border-orange-200' :
              summary.safety_summary.startsWith('GOOD')     ? 'bg-green-50 border-green-200' :
                                                               'bg-yellow-50 border-yellow-200'
            }`}>
              <p className="text-xs font-semibold text-slate-600 mb-1">Safety Assessment</p>
              <p className="text-xs text-slate-700 leading-relaxed">{summary.safety_summary}</p>
            </div>
          )}

          {/* Recommendations */}
          {report.improvement_suggestions?.length > 0 && (
            <div>
              <p className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-2">
                Recommendations
              </p>
              <div className="space-y-2">
                {report.improvement_suggestions.map((s, i) => (
                  <div key={i} className="flex gap-2 p-2.5 bg-blue-50 border border-blue-100 rounded">
                    <div className="w-1.5 h-1.5 rounded-full bg-blue-500 mt-1 flex-shrink-0" />
                    <p className="text-xs text-blue-800 leading-relaxed">{s}</p>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Active agents */}
          {report.agents_active?.length > 0 && (
            <div>
              <p className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-2">
                Active Agents
              </p>
              <div className="flex flex-wrap gap-1.5">
                {report.agents_active.map(agent => (
                  <span
                    key={agent}
                    className="text-xs px-2 py-0.5 rounded-full bg-blue-50 text-blue-700 border border-blue-100 font-mono"
                  >
                    {agent}
                  </span>
                ))}
              </div>
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="px-5 py-3 border-t border-slate-100 flex items-center justify-between flex-shrink-0">
          <p className="text-xs text-slate-400 font-mono">
            Generated: {report.generated_at_utc || '—'}
          </p>
          <button
            onClick={onClose}
            className="px-4 py-1.5 text-xs font-medium text-white bg-blue-700 hover:bg-blue-800 rounded transition-colors"
          >
            Close
          </button>
        </div>
      </div>
    </div>
  )
}
