import React from 'react'
import { User, ShieldAlert, Cpu } from 'lucide-react'

const AGENTS = [
  { id: 1, name: 'InputAgent' },
  { id: 2, name: 'AnatomyAgent' },
  { id: 3, name: 'SimulationAgent' },
  { id: 4, name: 'RiskAnalysisAgent' },
  { id: 5, name: 'ComplianceGuardrailAgent' },
  { id: 6, name: 'ExplainabilityAgent' },
  { id: 7, name: 'AuditAgent' },
]

function RiskBar({ label, value }) {
  const pct = Math.round((value || 0) * 100)
  const fill =
    pct >= 75 ? 'bg-[#C43D45]' :
    pct >= 40 ? 'bg-[#C58A28]' : 'bg-[#21845A]'
  return (
    <div className="mb-2">
      <div className="flex justify-between mb-1">
        <span className="text-xs text-[#74747D]">{label}</span>
        <span className="text-xs font-mono text-[#25252B] font-medium">{pct}%</span>
      </div>
      <div className="h-1.5 bg-[#F6F5F3] rounded-full overflow-hidden border border-[#E8E5E3]">
        <div className={`h-full rounded-full transition-all duration-300 ${fill}`} style={{ width: `${pct}%` }} />
      </div>
    </div>
  )
}

function SectionLabel({ icon: Icon, children }) {
  return (
    <div className="flex items-center gap-1.5 mb-2.5">
      {Icon && <Icon className="w-3.5 h-3.5 text-[#762D46]" aria-hidden="true" />}
      <p className="text-[11px] font-semibold text-[#74747D] uppercase tracking-wider">{children}</p>
    </div>
  )
}

export default function Sidebar({ patientData, anatomyModel, lastResult }) {
  const riskProfile = patientData?.patient_risk_profile
  const hasLastExecution = Boolean(lastResult?.compliance_status)

  return (
    <aside
      aria-label="Anatomical and Patient Context"
      className="w-full lg:w-64 flex-shrink-0 flex flex-col border-b lg:border-b-0 lg:border-r border-[#E8E5E3] bg-white lg:overflow-y-auto"
    >
      {/* Patient Profile */}
      <div className="p-3.5 border-b border-[#E8E5E3]">
        <SectionLabel icon={User}>Patient Profile</SectionLabel>
        {patientData ? (
          <div className="space-y-1.5 bg-[#FAF9F7] rounded-lg p-2.5 border border-[#E8E5E3]">
            {[
              ['ID', patientData.patient_id || 'DEMO-001'],
              ['Age', patientData.age ? `${patientData.age} yrs` : '—'],
              ['Organ', patientData.organ || patientData.anatomy_model?.organ || '—'],
              ['Modality', patientData.scan_metadata?.modality || (patientData.anatomy_model?.model_type ? 'CT' : '—')],
            ].map(([label, val]) => (
              <div key={label} className="flex justify-between items-baseline">
                <span className="text-xs text-[#74747D]">{label}</span>
                <span className="text-xs font-mono font-medium text-[#25252B] capitalize">{String(val)}</span>
              </div>
            ))}
          </div>
        ) : (
          <p className="text-xs text-[#74747D]">No patient loaded</p>
        )}
      </div>

      {/* Comorbidities */}
      {patientData?.comorbidities?.length > 0 && (
        <div className="p-3.5 border-b border-[#E8E5E3]">
          <SectionLabel>Comorbidities</SectionLabel>
          <div className="flex flex-wrap gap-1.5">
            {patientData.comorbidities.map((c) => (
              <span
                key={c}
                className="text-[11px] px-2 py-0.5 rounded-md bg-[#EDE6E9] text-[#762D46] font-medium capitalize"
              >
                {c.replace(/_/g, ' ')}
              </span>
            ))}
          </div>
        </div>
      )}

      {/* Risk Baseline */}
      {riskProfile && (
        <div className="p-3.5 border-b border-[#E8E5E3]">
          <SectionLabel>Risk Baseline</SectionLabel>
          <RiskBar label="Comorbidity" value={riskProfile.comorbidity_risk} />
          <RiskBar label="Age Factor" value={riskProfile.age_risk} />
          <RiskBar label="Baseline" value={riskProfile.baseline_risk} />
        </div>
      )}

      {/* Critical Zones */}
      {anatomyModel?.critical_zones?.length > 0 && (
        <div className="p-3.5 border-b border-[#E8E5E3]">
          <SectionLabel icon={ShieldAlert}>Critical Zones ({anatomyModel.critical_zones.length})</SectionLabel>
          <div className="space-y-1.5">
            {anatomyModel.critical_zones.map((z) => (
              <div key={z.id} className="flex items-center justify-between gap-2 bg-[#FAF9F7] px-2.5 py-1.5 rounded-md border border-[#E8E5E3]">
                <div className="flex items-center gap-2 min-w-0">
                  <span
                    className={`w-2 h-2 rounded-full flex-shrink-0 ${
                      z.criticality === 'critical' ? 'bg-[#C43D45]' : 'bg-[#C58A28]'
                    }`}
                  />
                  <span className="text-xs font-medium text-[#25252B] truncate">{z.name}</span>
                </div>
                <span className="text-[11px] font-mono text-[#74747D] flex-shrink-0">r={z.radius}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Analytical Agents */}
      <div className="p-3.5 mt-auto">
        <SectionLabel icon={Cpu}>
          7-Agent Pipeline ({hasLastExecution ? 'last run complete' : 'awaiting action'})
        </SectionLabel>
        <div className="space-y-1">
          {AGENTS.map((a) => (
            <div key={a.id} className="flex items-center justify-between py-0.5">
              <div className="flex items-center gap-2 min-w-0">
                <span className="w-4 h-4 rounded bg-[#EDE6E9] text-[#762D46] text-[10px] font-mono font-semibold flex items-center justify-center flex-shrink-0">
                  {a.id}
                </span>
                <span className="text-xs text-[#25252B] truncate">{a.name}</span>
              </div>
              <span
                className={`text-[10px] font-mono font-medium flex-shrink-0 ${
                  hasLastExecution ? 'text-[#21845A]' : 'text-[#74747D]'
                }`}
              >
                {hasLastExecution ? 'executed' : 'idle'}
              </span>
            </div>
          ))}
        </div>
      </div>
    </aside>
  )
}
