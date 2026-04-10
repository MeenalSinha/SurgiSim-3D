import React, { useState } from 'react'

const STATUS_DOT = {
  APPROVED: 'bg-green-500',
  ADVISORY: 'bg-yellow-500',
  FLAGGED:  'bg-orange-500',
  BLOCKED:  'bg-red-500',
}

function AuditEntry({ entry }) {
  const [expanded, setExpanded] = useState(false)
  const isFullEntry = !!entry.compliance_decision
  const timestamp = entry.timestamp || ''
  const timeStr = timestamp ? timestamp.split('T')[1]?.slice(0, 8) : ''

  return (
    <div
      className={`border-b border-slate-100 last:border-0 ${isFullEntry ? 'cursor-pointer hover:bg-slate-50' : ''}`}
      onClick={() => isFullEntry && setExpanded(e => !e)}
    >
      <div className="flex items-start gap-2 px-3 py-2.5">
        <div className="flex-shrink-0 mt-1">
          <div className={`w-2 h-2 rounded-full ${
            isFullEntry
              ? (STATUS_DOT[entry.compliance_decision?.status] || 'bg-slate-400')
              : 'bg-slate-200'
          }`} />
        </div>

        <div className="flex-1 min-w-0">
          <div className="flex items-center justify-between gap-2">
            <span className="text-xs font-semibold text-slate-700 truncate">
              {isFullEntry ? `Action #${entry.action_number}` : (entry.agent || 'System')}
            </span>
            <span className="text-xs font-mono text-slate-400 flex-shrink-0">{timeStr}</span>
          </div>

          {isFullEntry ? (
            <div className="flex items-center gap-2 mt-0.5">
              <span className={`text-xs px-1.5 py-0.5 rounded font-medium ${
                entry.compliance_decision.status === 'BLOCKED'  ? 'bg-red-100 text-red-700' :
                entry.compliance_decision.status === 'FLAGGED'  ? 'bg-orange-100 text-orange-700' :
                entry.compliance_decision.status === 'APPROVED' ? 'bg-green-100 text-green-700' :
                'bg-yellow-100 text-yellow-700'
              }`}>
                {entry.compliance_decision.status}
              </span>
              <span className="text-xs font-mono text-slate-500">
                {(entry.risk_analysis.risk_score * 100).toFixed(0)}% risk
              </span>
              <span className="text-xs text-slate-400 capitalize">
                {entry.action?.type || 'incision'}
              </span>
            </div>
          ) : (
            <p className="text-xs text-slate-400 font-mono truncate">{entry.event}</p>
          )}
        </div>

        {isFullEntry && (
          <svg
            width="12" height="12" viewBox="0 0 12 12" fill="none"
            className={`flex-shrink-0 mt-1 transition-transform text-slate-400 ${expanded ? 'rotate-180' : ''}`}
          >
            <path d="M2 4l4 4 4-4" stroke="currentColor" strokeWidth="1.2" strokeLinecap="round" strokeLinejoin="round"/>
          </svg>
        )}
      </div>

      {isFullEntry && expanded && (
        <div className="px-3 pb-3 animate-fade-in">
          <div className="bg-slate-50 rounded border border-slate-200 divide-y divide-slate-100">
            {/* Coordinates */}
            <div className="px-3 py-2">
              <p className="text-xs text-slate-400 mb-0.5">Coordinates</p>
              <p className="text-xs font-mono text-slate-700">
                ({entry.action.coordinates?.x?.toFixed(4)},&nbsp;
                {entry.action.coordinates?.y?.toFixed(4)},&nbsp;
                {entry.action.coordinates?.z?.toFixed(4)})
              </p>
            </div>

            {/* Risk */}
            <div className="px-3 py-2 grid grid-cols-2 gap-x-4 gap-y-1">
              {[
                ['Risk Score', `${(entry.risk_analysis.risk_score * 100).toFixed(1)}%`],
                ['Risk Level', entry.risk_analysis.risk_level],
                ['Bleeding',   `${(entry.risk_analysis.bleeding_risk * 100).toFixed(0)}%`],
                ['Nerve',      `${(entry.risk_analysis.nerve_damage_risk * 100).toFixed(0)}%`],
                ['Structures', entry.risk_analysis.structures_affected],
                ['Violated',   entry.risk_analysis.structures_violated],
              ].map(([label, val]) => (
                <div key={label} className="flex justify-between">
                  <span className="text-xs text-slate-400">{label}</span>
                  <span className="text-xs font-mono text-slate-700 capitalize">{val}</span>
                </div>
              ))}
            </div>

            {/* Compliance */}
            <div className="px-3 py-2">
              <p className="text-xs text-slate-400 mb-0.5">Rule Triggered</p>
              <p className="text-xs font-mono text-slate-700">
                {entry.compliance_decision.primary_rule_id} — {entry.compliance_decision.primary_rule_name}
              </p>
            </div>

            {/* Outcome */}
            {entry.outcome && (
              <div className="px-3 py-2">
                <p className="text-xs text-slate-400 mb-0.5">Outcome</p>
                <p className="text-xs text-slate-600">{entry.outcome.notes}</p>
              </div>
            )}

            {/* Entry ID */}
            <div className="px-3 py-1.5">
              <p className="text-xs font-mono text-slate-400">{entry.entry_id}</p>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

export default function AuditLog({ entries }) {
  if (!entries || entries.length === 0) {
    return (
      <div className="p-4 flex flex-col items-center justify-center h-48 text-center">
        <div className="w-10 h-10 rounded-full bg-slate-100 flex items-center justify-center mb-3">
          <svg width="18" height="18" viewBox="0 0 18 18" fill="none">
            <rect x="3" y="2" width="12" height="14" rx="2" stroke="#94a3b8" strokeWidth="1.5"/>
            <path d="M6 6h6M6 9h6M6 12h4" stroke="#94a3b8" strokeWidth="1.2" strokeLinecap="round"/>
          </svg>
        </div>
        <p className="text-xs text-slate-400">Audit trail will appear after surgical actions are performed.</p>
      </div>
    )
  }

  // Show most-recent first; use unique entry_id as key
  const reversed = [...entries].reverse()

  return (
    <div className="animate-fade-in">
      <div className="px-3 py-2 bg-slate-50 border-b border-slate-100 flex items-center justify-between">
        <p className="text-xs text-slate-500 font-mono">{entries.length} logged action{entries.length !== 1 ? 's' : ''}</p>
        <p className="text-xs text-slate-400">Click to expand</p>
      </div>
      <div>
        {reversed.map((entry) => (
          <AuditEntry
            key={entry.entry_id || `${entry.timestamp}-${entry.action_number || 0}`}
            entry={entry}
          />
        ))}
      </div>
    </div>
  )
}
