import React, { useState, useEffect, useRef } from 'react'
import { Check } from 'lucide-react'

const STEPS = [
  { id: 1, label: 'Input' },
  { id: 2, label: 'Anatomy' },
  { id: 3, label: 'Simulation' },
  { id: 4, label: 'Risk Analysis' },
  { id: 5, label: 'Compliance' },
  { id: 6, label: 'Explainability' },
  { id: 7, label: 'Audit' },
]

const STATUS_COLORS = {
  APPROVED:    'text-[#21845A]',
  ADVISORY:    'text-[#C58A28]',
  FLAGGED:     'text-[#C58A28]',
  BLOCKED:     'text-[#C43D45]',
  FAIL_CLOSED: 'text-[#C43D45]',
}

export default function AgentPipeline({ active, lastResult, result }) {
  const effectiveResult = lastResult || result
  const [activeStep, setActiveStep] = useState(-1)
  const timersRef = useRef([])

  useEffect(() => {
    timersRef.current.forEach(clearTimeout)
    timersRef.current = []

    if (!active) {
      if (effectiveResult) setActiveStep(STEPS.length - 1)
      return
    }

    setActiveStep(-1)
    STEPS.forEach((_, i) => {
      const t = setTimeout(() => setActiveStep(i), i * 260)
      timersRef.current.push(t)
    })

    return () => timersRef.current.forEach(clearTimeout)
  }, [active]) // eslint-disable-line react-hooks/exhaustive-deps

  const getState = (idx) => {
    if (activeStep === -1 && !effectiveResult) return 'idle'
    if (idx <= activeStep) return idx === activeStep ? 'active' : 'done'
    return 'idle'
  }

  return (
    <div className="flex items-center px-4 py-2 bg-[#FAF9F7] border-t border-b border-[#E8E5E3] gap-2 flex-shrink-0 overflow-x-auto">
      <span
        className="text-[11px] text-[#74747D] font-mono font-semibold flex-shrink-0"
        title="7-agent analytical pipeline sequence"
      >
        Pipeline:
      </span>

      {STEPS.map((step, idx) => {
        const state = getState(idx)
        return (
          <React.Fragment key={step.id}>
            <div className="flex items-center gap-1.5 flex-shrink-0">
              <div
                className={`w-5 h-5 rounded-md flex items-center justify-center font-mono text-[11px] transition-colors ${
                  state === 'done'
                    ? 'bg-[#21845A]/15 text-[#21845A] border border-[#21845A]/30'
                    : state === 'active'
                    ? 'bg-[#762D46] text-white'
                    : 'bg-white text-[#74747D] border border-[#E8E5E3]'
                }`}
              >
                {state === 'done' ? <Check className="w-3 h-3" aria-hidden="true" /> : step.id}
              </div>
              <span
                className={`text-xs hidden md:block ${
                  state === 'active'
                    ? 'text-[#762D46] font-semibold'
                    : state === 'done'
                    ? 'text-[#25252B]'
                    : 'text-[#74747D]'
                }`}
              >
                {step.label}
              </span>
            </div>
            {idx < STEPS.length - 1 && (
              <div
                className={`w-2.5 h-px flex-shrink-0 ${
                  state === 'done' ? 'bg-[#21845A]/50' : 'bg-[#E8E5E3]'
                }`}
              />
            )}
          </React.Fragment>
        )
      })}

      {effectiveResult && (
        <div className="ml-auto flex items-center gap-3 flex-shrink-0 pl-2">
          <span className="text-xs font-mono text-[#74747D]">
            Score:{' '}
            <span
              className={`font-semibold ${
                effectiveResult.risk_level === 'critical' || effectiveResult.risk_level === 'high'
                  ? 'text-[#C43D45]'
                  : effectiveResult.risk_level === 'moderate'
                  ? 'text-[#C58A28]'
                  : 'text-[#21845A]'
              }`}
            >
              {(effectiveResult.risk_score * 100).toFixed(0)}%
            </span>
          </span>
          <span
            className={`text-xs font-mono font-semibold ${
              STATUS_COLORS[effectiveResult.compliance_status] || 'text-[#25252B]'
            }`}
          >
            {effectiveResult.compliance_status}
          </span>
        </div>
      )}
    </div>
  )
}
