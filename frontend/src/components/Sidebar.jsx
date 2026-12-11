import React from 'react'

const AGENTS = [
  { id: 1, name: 'Input Agent',         color: 'bg-blue-100 text-blue-700' },
  { id: 2, name: 'Anatomy Agent',       color: 'bg-indigo-100 text-indigo-700' },
  { id: 3, name: 'Simulation Agent',    color: 'bg-violet-100 text-violet-700' },
  { id: 4, name: 'Risk Agent',          color: 'bg-orange-100 text-orange-700' },
  { id: 5, name: 'Compliance Agent',    color: 'bg-red-100 text-red-700' },
  { id: 6, name: 'Explainability Agent',color: 'bg-emerald-100 text-emerald-700' },
  { id: 7, name: 'Audit Agent',         color: 'bg-slate-100 text-slate-700' },
]

function RiskBar({ label, value }) {
  const pct = Math.round((value || 0) * 100)
  const fill =
    pct >= 75 ? 'bg-red-500'    :
    pct >= 50 ? 'bg-orange-500' :
    pct >= 20 ? 'bg-yellow-500' : 'bg-green-500'
  return (
    <div className="mb-2">
      <div className="flex justify-between mb-0.5">
        <span className="text-xs text-slate-500">{label}</span>
        <span className="text-xs font-mono text-slate-700">{pct}%</span>
      </div>
      <div className="h-1.5 bg-slate-100 rounded-full overflow-hidden">
        <div className={`h-full rounded-full transition-all duration-500 ${fill}`} style={{ width: `${pct}%` }} />
      </div>
    </div>
  )
}

function SectionLabel({ children }) {
  return (
    <p className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-2">
      {children}
    </p>
  )
}

export default function Sidebar({ patientData, anatomyModel, lastResult }) {
  const riskProfile = patientData?.patient_risk_profile
  const hasLastExecution = Boolean(lastResult?.compliance_status)

  return (
    <div className="w-full lg:w-56 flex-shrink-0 flex flex-col border-b lg:border-b-0 lg:border-r border-slate-200 bg-white lg:overflow-y-auto">

      {/* Patient Profile */}
      <div className="p-3 border-b border-slate-100">
        <SectionLabel>Patient Profile</SectionLabel>
        {patientData ? (
          <div className="space-y-1.5">
            {[
              ['ID',       patientData.patient_id || 'DEMO-001'],
              ['Age',      patientData.age ? `${patientData.age} yrs` : '—'],
              ['Organ',    patientData.organ || patientData.anatomy_model?.organ || '—'],
              ['Modality', patientData.scan_metadata?.modality || patientData.anatomy_model?.model_type ? 'CT' : '—'],
            ].map(([label, val]) => (
              <div key={label} className="flex justify-between items-baseline">
                <span className="text-xs text-slate-400">{label}</span>
                <span className="text-xs font-mono text-slate-700 capitalize">{String(val)}</span>
              </div>
            ))}
          </div>
        ) : (
          <p className="text-xs text-slate-400">No patient loaded</p>
        )}
      </div>

      {/* Comorbidities */}
      {patientData?.comorbidities?.length > 0 && (
        <div className="p-3 border-b border-slate-100">
          <SectionLabel>Comorbidities</SectionLabel>
          <div className="space-y-1">
            {patientData.comorbidities.map(c => (
              <div key={c} className="flex items-center gap-1.5">
                <div className="w-1.5 h-1.5 rounded-full bg-orange-400 flex-shrink-0" />
                <span className="text-xs text-slate-600 capitalize">{c.replace(/_/g, ' ')}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Risk Baseline */}
      {riskProfile && (
        <div className="p-3 border-b border-slate-100">
          <SectionLabel>Risk Baseline</SectionLabel>
          <RiskBar label="Comorbidity"  value={riskProfile.comorbidity_risk} />
          <RiskBar label="Age Factor"   value={riskProfile.age_risk} />
          <RiskBar label="Baseline"     value={riskProfile.baseline_risk} />
        </div>
      )}

      {/* Critical Zones */}
      {anatomyModel?.critical_zones?.length > 0 && (
        <div className="p-3 border-b border-slate-100">
          <SectionLabel>Critical Zones ({anatomyModel.critical_zones.length})</SectionLabel>
          <div className="space-y-1.5">
            {anatomyModel.critical_zones.map(z => (
              <div key={z.id} className="flex items-start gap-1.5">
                <div className={`w-1.5 h-1.5 rounded-full mt-1 flex-shrink-0 ${
                  z.criticality === 'critical' ? 'bg-red-500' :
                  z.criticality === 'high'     ? 'bg-orange-400' : 'bg-yellow-400'
                }`} />
                <div className="min-w-0">
                  <p className="text-xs text-slate-700 leading-snug">{z.name}</p>
                  <p className="text-xs text-slate-400 capitalize leading-snug">
                    {z.type.replace(/_/g, ' ')}
                  </p>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Agent System */}
      <div className="p-3">
        <SectionLabel>Agent System</SectionLabel>
        <div className="space-y-1.5">
          {AGENTS.map(agent => (
            <div key={agent.id} className="flex items-center gap-2">
              <div className={`w-4 h-4 rounded flex items-center justify-center flex-shrink-0 ${agent.color}`}>
                <span className="font-mono font-semibold" style={{ fontSize: '9px' }}>{agent.id}</span>
              </div>
              <p className="text-xs text-slate-600 leading-tight truncate">{agent.name}</p>
            </div>
          ))}
        </div>

        <div className="mt-3 pt-3 border-t border-slate-100 flex items-center gap-1.5">
          <div className={`w-2 h-2 rounded-full ${hasLastExecution ? 'bg-blue-600' : 'bg-slate-400'}`} />
          <span className="text-xs text-slate-500">
            {hasLastExecution
              ? `Last pipeline run: ${lastResult.compliance_status}`
              : '7-agent pipeline (awaiting action)'}
          </span>
        </div>

        <div className="mt-3 p-2.5 bg-blue-50 border border-blue-100 rounded text-xs text-blue-800 leading-relaxed">
          Each surgical action triggers a coordinated multi-agent loop involving
          risk analysis, compliance validation, explanation generation, and audit logging.
          For instance, if an incision intersects a critical artery, the compliance agent
          flags the action as unsafe and prevents progression.
          All agent decisions are logged with timestamps and reasoning, ensuring full traceability.
        </div>
      </div>

    </div>
  )
}
