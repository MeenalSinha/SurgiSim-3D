import React, { useState, useMemo } from 'react'

const STATUS_DOT = {
  APPROVED: 'bg-green-500',
  ADVISORY: 'bg-yellow-500',
  FLAGGED: 'bg-orange-500',
  BLOCKED: 'bg-red-500',
  FAIL_CLOSED: 'bg-red-700',
}

function AuditEntry({ entry }) {
  const [expanded, setExpanded] = useState(false)
  const isFullEntry = !!entry.compliance_decision
  const timestamp = entry.timestamp || ''
  const timeStr = timestamp ? timestamp.split('T')[1]?.slice(0, 8) : ''
  const status = entry.compliance_decision?.status || 'UNKNOWN'
  const qnxOutcome = entry.arbitration?.qnx_outcome

  return (
    <div
      className={`border-b border-slate-100 last:border-0 ${isFullEntry ? 'cursor-pointer hover:bg-slate-50' : ''}`}
      onClick={() => isFullEntry && setExpanded((e) => !e)}
    >
      <div className="flex items-start gap-2 px-3 py-2.5">
        <div className="flex-shrink-0 mt-1">
          <div className={`w-2 h-2 rounded-full ${isFullEntry ? (STATUS_DOT[status] || 'bg-slate-400') : 'bg-slate-200'}`} />
        </div>

        <div className="flex-1 min-w-0">
          <div className="flex items-center justify-between gap-2">
            <span className="text-xs font-semibold text-slate-700 truncate">
              {isFullEntry ? `Action #${entry.action_number}` : (entry.agent || 'System')}
            </span>
            <span className="text-xs font-mono text-slate-400 flex-shrink-0">{timeStr}</span>
          </div>

          {isFullEntry ? (
            <div className="flex flex-wrap items-center gap-1.5 mt-0.5">
              <span
                className={`text-xs px-1.5 py-0.5 rounded font-medium ${
                  status === 'BLOCKED' || status === 'FAIL_CLOSED'
                    ? 'bg-red-100 text-red-700'
                    : status === 'FLAGGED'
                    ? 'bg-orange-100 text-orange-700'
                    : status === 'APPROVED'
                    ? 'bg-green-100 text-green-700'
                    : 'bg-yellow-100 text-yellow-700'
                }`}
              >
                {status}
              </span>
              {qnxOutcome && (
                <span className="text-xs font-mono px-1 py-0.5 bg-slate-100 text-slate-600 rounded">
                  QNX:{qnxOutcome}
                </span>
              )}
              {entry.risk_analysis?.risk_score != null && (
                <span className="text-xs font-mono text-slate-500">
                  {(entry.risk_analysis.risk_score * 100).toFixed(0)}% risk
                </span>
              )}
            </div>
          ) : (
            <p className="text-xs text-slate-400 font-mono truncate">{entry.event}</p>
          )}
        </div>
      </div>

      {isFullEntry && expanded && (
        <div className="px-3 pb-3">
          <div className="bg-slate-50 rounded border border-slate-200 divide-y divide-slate-100 text-xs">
            <div className="px-3 py-1.5">
              <p className="text-slate-400">Coordinates</p>
              <p className="font-mono text-slate-700">
                ({entry.action?.coordinates?.x?.toFixed(4)}, {entry.action?.coordinates?.y?.toFixed(4)}, {entry.action?.coordinates?.z?.toFixed(4)})
              </p>
            </div>
            {entry.correlation_id && (
              <div className="px-3 py-1.5">
                <p className="text-slate-400">Correlation ID</p>
                <p className="font-mono text-slate-700">{entry.correlation_id}</p>
              </div>
            )}
            {entry.arbitration?.arbitration_reason && (
              <div className="px-3 py-1.5">
                <p className="text-slate-400">Arbitration</p>
                <p className="text-slate-600">{entry.arbitration.arbitration_reason}</p>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  )
}

export default function AuditLog({ entries = [] }) {
  const [query, setQuery] = useState('')
  const [statusFilter, setStatusFilter] = useState('ALL')

  const filtered = useMemo(() => {
    return entries.filter((e) => {
      const st = e.compliance_decision?.status || ''
      if (statusFilter !== 'ALL' && st !== statusFilter) return false
      if (query.trim()) {
        const q = query.trim().toLowerCase()
        const hay = `${e.correlation_id || ''} ${e.action_id || ''} ${st} ${e.action?.type || ''}`.toLowerCase()
        if (!hay.includes(q)) return false
      }
      return true
    })
  }, [entries, query, statusFilter])

  return (
    <div className="flex flex-col h-full">
      <div className="p-2 border-b border-slate-100 flex gap-1.5 bg-slate-50">
        <input
          type="search"
          aria-label="Filter audit events"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Search correlation or action..."
          className="flex-1 px-2 py-1 text-xs border border-slate-200 rounded bg-white"
        />
        <select
          aria-label="Filter by outcome status"
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="px-1.5 py-1 text-xs border border-slate-200 rounded bg-white"
        >
          <option value="ALL">All</option>
          <option value="APPROVED">Approved</option>
          <option value="FLAGGED">Flagged</option>
          <option value="BLOCKED">Blocked</option>
          <option value="FAIL_CLOSED">Fail-Closed</option>
        </select>
      </div>

      {filtered.length === 0 ? (
        <div className="p-4 text-center text-xs text-slate-400">
          No audit events match current filter.
        </div>
      ) : (
        <div className="divide-y divide-slate-100 overflow-y-auto">
          {filtered.map((entry, idx) => (
            <AuditEntry key={entry.event_id || entry.entry_id || idx} entry={entry} />
          ))}
        </div>
      )}
    </div>
  )
}
