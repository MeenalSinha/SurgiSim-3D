import React from 'react'

const STATUS_CONFIG = {
  APPROVED: {
    bg: 'bg-green-50',
    border: 'border-green-300',
    text: 'text-green-700',
    label: 'Action Approved',
    icon: (
      <svg width="20" height="20" viewBox="0 0 20 20" fill="none">
        <circle cx="10" cy="10" r="8" stroke="#16a34a" strokeWidth="1.5" />
        <path d="M6 10l3 3 5-5" stroke="#16a34a" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
    ),
  },
  ADVISORY: {
    bg: 'bg-yellow-50',
    border: 'border-yellow-300',
    text: 'text-yellow-700',
    label: 'Advisory Notice',
    icon: (
      <svg width="20" height="20" viewBox="0 0 20 20" fill="none">
        <circle cx="10" cy="10" r="8" stroke="#d97706" strokeWidth="1.5" />
        <path d="M10 7v4" stroke="#d97706" strokeWidth="1.5" strokeLinecap="round" />
        <circle cx="10" cy="13.5" r="0.75" fill="#d97706" />
      </svg>
    ),
  },
  FLAGGED: {
    bg: 'bg-orange-50',
    border: 'border-orange-300',
    text: 'text-orange-700',
    label: 'Action Flagged',
    icon: (
      <svg width="20" height="20" viewBox="0 0 20 20" fill="none">
        <path d="M10 3L17.5 17H2.5L10 3z" stroke="#ea580c" strokeWidth="1.5" strokeLinejoin="round" />
        <path d="M10 8v3.5" stroke="#ea580c" strokeWidth="1.5" strokeLinecap="round" />
        <circle cx="10" cy="13.5" r="0.75" fill="#ea580c" />
      </svg>
    ),
  },
  BLOCKED: {
    bg: 'bg-red-50',
    border: 'border-red-400',
    text: 'text-red-700',
    label: 'Action Blocked',
    icon: (
      <svg width="20" height="20" viewBox="0 0 20 20" fill="none">
        <circle cx="10" cy="10" r="8" stroke="#dc2626" strokeWidth="1.5" />
        <path d="M7 7l6 6M13 7l-6 6" stroke="#dc2626" strokeWidth="1.5" strokeLinecap="round" />
      </svg>
    ),
  },
}

const SEVERITY_COLORS = {
  CRITICAL: 'text-red-700 bg-red-100',
  HIGH: 'text-orange-700 bg-orange-100',
  MODERATE: 'text-yellow-700 bg-yellow-100',
  LOW: 'text-green-700 bg-green-100',
}

export default function CompliancePanel({ result }) {
  if (!result) {
    return (
      <div className="p-4 flex flex-col items-center justify-center h-48 text-center">
        <div className="w-10 h-10 rounded-full bg-slate-100 flex items-center justify-center mb-3">
          <svg width="18" height="18" viewBox="0 0 18 18" fill="none">
            <rect x="3" y="3" width="12" height="12" rx="2" stroke="#94a3b8" strokeWidth="1.5" />
            <path d="M6 9h6M6 12h4" stroke="#94a3b8" strokeWidth="1.5" strokeLinecap="round" />
          </svg>
        </div>
        <p className="text-xs text-slate-400">Compliance results will appear after a surgical action is simulated.</p>
      </div>
    )
  }

  const status = result.compliance_status
  const config = STATUS_CONFIG[status] || STATUS_CONFIG.ADVISORY
  const isBlocked = status === 'BLOCKED'

  return (
    <div className="animate-slide-in">
      {/* Main status banner */}
      <div className={`m-3 rounded-lg border p-3 ${config.bg} ${config.border} ${isBlocked ? 'pulse-danger' : ''}`}>
        <div className="flex items-center gap-2 mb-1.5">
          {config.icon}
          <span className={`text-sm font-bold ${config.text}`}>{config.label}</span>
        </div>
        <p className={`text-xs ${config.text}`}>
          {result.triggered_rules?.[0]?.message || 'Compliance evaluated.'}
        </p>
      </div>

      {/* Can proceed indicator */}
      <div className="px-3 mb-3">
        <div className={`flex items-center gap-2 rounded px-3 py-2 border ${
          result.can_proceed
            ? 'bg-green-50 border-green-200'
            : 'bg-red-50 border-red-200'
        }`}>
          <div className={`w-2 h-2 rounded-full ${result.can_proceed ? 'bg-green-500' : 'bg-red-500'}`} />
          <span className={`text-xs font-medium ${result.can_proceed ? 'text-green-700' : 'text-red-700'}`}>
            {result.can_proceed ? 'Surgeon may proceed with caution' : 'Action is blocked — must re-approach'}
          </span>
        </div>
      </div>

      {/* Triggered rules */}
      {result.triggered_rules?.length > 0 && (
        <div className="px-3 mb-3">
          <p className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-2">
            Rules Evaluated ({result.triggered_rules.length})
          </p>
          <div className="space-y-2">
            {result.triggered_rules.map((rule, i) => (
              <div key={i} className="bg-slate-50 border border-slate-200 rounded p-2.5">
                <div className="flex items-center justify-between mb-1">
                  <span className="text-xs font-mono text-slate-500">{rule.rule_id}</span>
                  <span className={`text-xs px-1.5 py-0.5 rounded font-medium ${
                    SEVERITY_COLORS[rule.severity] || 'text-slate-600 bg-slate-100'
                  }`}>
                    {rule.severity}
                  </span>
                </div>
                <p className="text-xs font-medium text-slate-700 mb-0.5">{rule.rule_name}</p>
                <p className="text-xs text-slate-500">{rule.message}</p>
                <p className="text-xs text-slate-400 mt-1 italic">{rule.guideline}</p>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
