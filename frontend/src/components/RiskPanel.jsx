import React from 'react'

function RiskGauge({ score }) {
  const pct = Math.round((score || 0) * 100)
  const color =
    pct >= 75 ? '#dc2626' :
    pct >= 50 ? '#d97706' :
    pct >= 20 ? '#f59e0b' : '#16a34a'
  const R = 36
  const circumference = 2 * Math.PI * R
  const filled = (pct / 100) * circumference

  return (
    <div className="flex flex-col items-center py-3">
      <div className="relative w-24 h-24">
        <svg width="96" height="96" viewBox="0 0 96 96">
          <circle cx="48" cy="48" r={R} fill="none" stroke="#e2e8f0" strokeWidth="7" />
          <circle
            cx="48" cy="48" r={R}
            fill="none"
            stroke={color}
            strokeWidth="7"
            strokeLinecap="round"
            strokeDasharray={`${filled} ${circumference}`}
            transform="rotate(-90 48 48)"
            style={{ transition: 'stroke-dasharray 0.5s ease, stroke 0.3s ease' }}
          />
        </svg>
        <div className="absolute inset-0 flex flex-col items-center justify-center">
          <span className="text-xl font-bold text-slate-800 font-mono leading-tight">{pct}%</span>
          <span className="text-xs text-slate-400 leading-tight">risk</span>
        </div>
      </div>
    </div>
  )
}

function ComponentBar({ label, value }) {
  const pct = Math.round((value || 0) * 100)
  const fill =
    pct >= 75 ? 'bg-red-500'    :
    pct >= 50 ? 'bg-orange-500' :
    pct >= 20 ? 'bg-yellow-500' : 'bg-green-500'
  return (
    <div className="mb-2.5">
      <div className="flex justify-between mb-1">
        <span className="text-xs text-slate-500">{label}</span>
        <span className="text-xs font-mono text-slate-700">{pct}%</span>
      </div>
      <div className="h-1.5 bg-slate-100 rounded-full overflow-hidden">
        <div className={`h-full rounded-full transition-all duration-500 ${fill}`} style={{ width: `${pct}%` }} />
      </div>
    </div>
  )
}

const LEVEL_BADGE = {
  safe:     'bg-green-100 text-green-800 border-green-300',
  moderate: 'bg-yellow-100 text-yellow-800 border-yellow-300',
  high:     'bg-red-100 text-red-800 border-red-300',
  critical: 'bg-red-200 text-red-900 border-red-400',
}

export default function RiskPanel({ result }) {
  if (!result) {
    return (
      <div className="p-4 flex flex-col items-center justify-center min-h-48 text-center">
        <div className="w-10 h-10 rounded-full bg-slate-100 flex items-center justify-center mb-3">
          <svg width="18" height="18" viewBox="0 0 18 18" fill="none">
            <circle cx="9" cy="9" r="7" stroke="#94a3b8" strokeWidth="1.5"/>
            <path d="M9 6v3.5" stroke="#94a3b8" strokeWidth="1.5" strokeLinecap="round"/>
            <circle cx="9" cy="13" r="0.75" fill="#94a3b8"/>
          </svg>
        </div>
        <p className="text-xs text-slate-400 leading-relaxed max-w-40">
          Click on the organ model to simulate a surgical incision and view risk analysis.
        </p>
      </div>
    )
  }

  const badge = LEVEL_BADGE[result.risk_level] || LEVEL_BADGE.moderate
  const cr = result.component_risks || {}

  return (
    <div className="animate-slide-in">
      {/* Gauge + level */}
      <div className="border-b border-slate-100">
        <RiskGauge score={result.risk_score} />
        <div className="flex justify-center pb-3">
          <span className={`px-2.5 py-0.5 rounded-full text-xs font-semibold border ${badge}`}>
            {(result.risk_level || 'unknown').toUpperCase()}
          </span>
        </div>
      </div>

      {/* Component risks */}
      <div className="p-3 border-b border-slate-100">
        <p className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-2.5">Component Risks</p>
        <ComponentBar label="Bleeding Risk"        value={cr.bleeding_risk} />
        <ComponentBar label="Nerve Damage Risk"    value={cr.nerve_damage_risk} />
        <ComponentBar label="Complication Risk"    value={cr.complication_probability} />
      </div>

      {/* Affected structures */}
      {result.affected_structures?.length > 0 && (
        <div className="p-3">
          <p className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-2">
            Affected Structures ({result.affected_structures.length})
          </p>
          <div className="space-y-2">
            {result.affected_structures.slice(0, 5).map((s, i) => (
              <div
                key={`${s.id}-${i}`}
                className={`rounded p-2 border ${
                  s.inside_zone
                    ? 'bg-red-50 border-red-200'
                    : 'bg-slate-50 border-slate-200'
                }`}
              >
                <div className="flex items-center justify-between mb-0.5">
                  <span className="text-xs font-medium text-slate-700">{s.name}</span>
                  {s.inside_zone && (
                    <span className="text-xs font-mono text-red-600 font-semibold">INSIDE ZONE</span>
                  )}
                </div>
                <div className="flex justify-between mb-1">
                  <span className="text-xs text-slate-400 capitalize">
                    {(s.type || '').replace(/_/g, ' ')}
                  </span>
                  <span className="text-xs font-mono text-slate-500">
                    d = {typeof s.distance === 'number' ? s.distance.toFixed(3) : '—'}
                  </span>
                </div>
                <div className="h-1 bg-slate-200 rounded-full overflow-hidden">
                  <div
                    className={`h-full rounded-full ${
                      s.criticality === 'critical' ? 'bg-red-500' :
                      s.criticality === 'high'     ? 'bg-orange-500' : 'bg-yellow-500'
                    }`}
                    style={{ width: `${(s.risk_contribution || 0) * 100}%` }}
                  />
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Footer */}
      <div className="px-3 py-2 border-t border-slate-100 bg-slate-50">
        <p className="text-xs font-mono text-slate-400">
          Action #{result.action_number}&nbsp;
          ({result.action?.x?.toFixed(3) ?? '—'},&nbsp;
          {result.action?.y?.toFixed(3) ?? '—'},&nbsp;
          {result.action?.z?.toFixed(3) ?? '—'})
        </p>
      </div>
    </div>
  )
}
