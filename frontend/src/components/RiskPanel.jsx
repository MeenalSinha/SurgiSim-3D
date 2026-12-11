import React from 'react'
import { Gauge } from 'lucide-react'

function RiskGauge({ score }) {
  const pct = Math.round((score || 0) * 100)
  const color =
    pct >= 75 ? '#C43D45' :
    pct >= 40 ? '#C58A28' : '#21845A'
  const R = 36
  const circumference = 2 * Math.PI * R
  const filled = (pct / 100) * circumference

  return (
    <div className="flex flex-col items-center py-3">
      <div className="relative w-24 h-24">
        <svg width="96" height="96" viewBox="0 0 96 96" aria-hidden="true">
          <circle cx="48" cy="48" r={R} fill="none" stroke="#E8E5E3" strokeWidth="7" />
          <circle
            cx="48"
            cy="48"
            r={R}
            fill="none"
            stroke={color}
            strokeWidth="7"
            strokeLinecap="round"
            strokeDasharray={`${filled} ${circumference}`}
            transform="rotate(-90 48 48)"
            style={{ transition: 'stroke-dasharray 0.35s ease, stroke 0.25s ease' }}
          />
        </svg>
        <div className="absolute inset-0 flex flex-col items-center justify-center">
          <span className="text-xl font-bold text-[#25252B] font-mono leading-tight">{pct}%</span>
          <span className="text-[11px] text-[#74747D] leading-tight">risk</span>
        </div>
      </div>
    </div>
  )
}

function ComponentBar({ label, value }) {
  const pct = Math.round((value || 0) * 100)
  const fill =
    pct >= 75 ? 'bg-[#C43D45]' :
    pct >= 40 ? 'bg-[#C58A28]' : 'bg-[#21845A]'
  return (
    <div className="mb-2.5">
      <div className="flex justify-between mb-1">
        <span className="text-xs text-[#74747D]">{label}</span>
        <span className="text-xs font-mono font-medium text-[#25252B]">{pct}%</span>
      </div>
      <div className="h-1.5 bg-[#F6F5F3] rounded-full overflow-hidden border border-[#E8E5E3]">
        <div className={`h-full rounded-full transition-all duration-300 ${fill}`} style={{ width: `${pct}%` }} />
      </div>
    </div>
  )
}

const LEVEL_BADGE = {
  safe:     'bg-[#21845A]/10 text-[#21845A] border-[#21845A]/30',
  moderate: 'bg-[#C58A28]/10 text-[#8B5E14] border-[#C58A28]/35',
  high:     'bg-[#C43D45]/10 text-[#C43D45] border-[#C43D45]/35',
  critical: 'bg-[#C43D45]/15 text-[#8C212A] border-[#C43D45]/50',
}

export default function RiskPanel({ result }) {
  if (!result) {
    return (
      <div className="p-6 flex flex-col items-center justify-center min-h-48 text-center">
        <div className="w-10 h-10 rounded-lg bg-[#EDE6E9] flex items-center justify-center mb-3">
          <Gauge className="w-5 h-5 text-[#762D46]" aria-hidden="true" />
        </div>
        <p className="text-xs text-[#74747D] leading-relaxed max-w-52">
          Click on the organ model or enter coordinates to simulate a surgical incision and view risk analysis.
        </p>
      </div>
    )
  }

  const badge = LEVEL_BADGE[result.risk_level] || LEVEL_BADGE.moderate
  const cr = result.component_risks || {}
  const structures = result.affected_structures || []

  return (
    <div className="animate-slide-in">
      {/* Gauge + level */}
      <div className="border-b border-[#E8E5E3] bg-[#FAF9F7]">
        <RiskGauge score={result.risk_score} />
        <div className="flex justify-center pb-3.5">
          <span className={`px-2.5 py-0.5 rounded-md text-xs font-semibold border ${badge}`}>
            {(result.risk_level || 'unknown').toUpperCase()}
          </span>
        </div>
      </div>

      {/* Component risks */}
      <div className="p-3.5 border-b border-[#E8E5E3]">
        <p className="text-[11px] font-semibold text-[#74747D] uppercase tracking-wider mb-2.5">Component Risks</p>
        <ComponentBar label="Bleeding Risk" value={cr.bleeding_risk} />
        <ComponentBar label="Tissue Damage" value={cr.tissue_damage_risk} />
        <ComponentBar label="Critical Proximity" value={cr.organ_criticality_risk ?? cr.criticality_risk} />
      </div>

      {/* Affected structures */}
      <div className="p-3.5">
        <p className="text-[11px] font-semibold text-[#74747D] uppercase tracking-wider mb-2">
          Affected Structures ({structures.length})
        </p>
        {structures.length === 0 ? (
          <p className="text-xs text-[#74747D]">No critical structures in immediate proximity.</p>
        ) : (
          <div className="space-y-2">
            {structures.map((s, i) => (
              <div key={i} className="bg-[#FAF9F7] border border-[#E8E5E3] rounded-lg p-2.5">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-semibold text-[#25252B]">{s.name || s.id}</span>
                  <span className="text-[11px] font-mono text-[#762D46] capitalize">{s.criticality}</span>
                </div>
                {typeof s.distance === 'number' && (
                  <p className="text-[11px] font-mono text-[#74747D] mt-0.5">
                    Distance: {s.distance.toFixed(3)} · Radius: {s.radius}
                  </p>
                )}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
