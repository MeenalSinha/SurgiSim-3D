import React, { useState, useEffect, useRef } from 'react'

const STEPS = [
  { id: 1, label: 'Simulation',   short: 'SIM'   },
  { id: 2, label: 'Risk Analysis',short: 'RISK'  },
  { id: 3, label: 'Compliance',   short: 'COMP'  },
  { id: 4, label: 'Reasoning',    short: 'EXPL'  },
  { id: 5, label: 'Audit',        short: 'AUDIT' },
]

const STATUS_COLORS = {
  APPROVED: 'text-green-600',
  ADVISORY: 'text-yellow-600',
  FLAGGED:  'text-orange-600',
  BLOCKED:  'text-red-600',
}

export default function AgentPipeline({ active, result }) {
  const [activeStep, setActiveStep] = useState(-1)
  const timersRef = useRef([])

  useEffect(() => {
    // Clear any running timers
    timersRef.current.forEach(clearTimeout)
    timersRef.current = []

    if (!active) {
      if (result) setActiveStep(STEPS.length - 1)
      return
    }

    setActiveStep(-1)
    STEPS.forEach((_, i) => {
      const t = setTimeout(() => setActiveStep(i), i * 380)
      timersRef.current.push(t)
    })

    return () => timersRef.current.forEach(clearTimeout)
  }, [active]) // eslint-disable-line react-hooks/exhaustive-deps

  const getState = (idx) => {
    if (activeStep === -1 && !result) return 'idle'
    if (idx <= activeStep) return idx === activeStep ? 'active' : 'done'
    return 'idle'
  }

  return (
    <div className="flex items-center px-4 py-2 bg-slate-50 border-b border-slate-200 gap-2 flex-shrink-0 overflow-x-auto">
      <span
        className="text-xs text-slate-400 font-mono flex-shrink-0 cursor-help"
        title="Each surgical action triggers a coordinated multi-agent loop involving risk analysis, compliance validation, explanation generation, and audit logging. For instance, if an incision intersects a critical artery, the compliance agent flags the action as unsafe and prevents progression. All agent decisions are logged with timestamps and reasoning, ensuring full traceability."
      >Pipeline:</span>

      {STEPS.map((step, idx) => {
        const state = getState(idx)
        return (
          <React.Fragment key={step.id}>
            <div className="flex items-center gap-1.5 flex-shrink-0">
              <div className={`w-5 h-5 rounded flex items-center justify-center font-mono text-xs transition-all duration-300 ${
                state === 'done'   ? 'bg-green-100 text-green-700 border border-green-300' :
                state === 'active' ? 'bg-blue-700 text-white scale-110' :
                                     'bg-white text-slate-400 border border-slate-200'
              }`}>
                {state === 'done' ? (
                  <svg width="10" height="10" viewBox="0 0 10 10" fill="none">
                    <path d="M2 5l2.5 2.5L8 3" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round"/>
                  </svg>
                ) : step.id}
              </div>
              <span className={`text-xs hidden md:block transition-colors ${
                state === 'active' ? 'text-blue-700 font-semibold' :
                state === 'done'   ? 'text-slate-600' : 'text-slate-400'
              }`}>
                {step.label}
              </span>
            </div>
            {idx < STEPS.length - 1 && (
              <div className={`w-3 h-px flex-shrink-0 transition-colors duration-300 ${
                state === 'done' ? 'bg-green-400' : 'bg-slate-200'
              }`} />
            )}
          </React.Fragment>
        )
      })}

      {/* Result summary */}
      {result && (
        <div className="ml-auto flex items-center gap-3 flex-shrink-0">
          <span className="text-xs font-mono text-slate-500">
            Score:&nbsp;
            <span className={`font-semibold ${
              result.risk_level === 'critical' ? 'text-red-700' :
              result.risk_level === 'high'     ? 'text-red-600' :
              result.risk_level === 'moderate' ? 'text-orange-600' : 'text-green-600'
            }`}>
              {(result.risk_score * 100).toFixed(0)}%
            </span>
          </span>
          <span className={`text-xs font-mono font-semibold ${STATUS_COLORS[result.compliance_status] || 'text-slate-500'}`}>
            {result.compliance_status}
          </span>
        </div>
      )}
    </div>
  )
}
