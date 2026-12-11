import React, { useState } from 'react'
import { HelpCircle, ChevronDown } from 'lucide-react'

function Step({ step }) {
  return (
    <div className="flex gap-2.5 mb-2.5">
      <div className="flex-shrink-0 w-5 h-5 rounded-md bg-[#762D46] text-white flex items-center justify-center font-mono text-xs">
        {step.step}
      </div>
      <div className="flex-1 min-w-0">
        <p className="text-xs font-semibold text-[#25252B]">{step.label}</p>
        <p className="text-xs text-[#74747D] leading-relaxed">{step.detail}</p>
      </div>
    </div>
  )
}

export default function ExplanationPanel({ result }) {
  const [showChain, setShowChain] = useState(false)

  if (!result?.explanation) {
    return (
      <div className="p-6 flex flex-col items-center justify-center h-48 text-center">
        <div className="w-10 h-10 rounded-lg bg-[#EDE6E9] flex items-center justify-center mb-3">
          <HelpCircle className="w-5 h-5 text-[#762D46]" aria-hidden="true" />
        </div>
        <p className="text-xs text-[#74747D]">AI reasoning will appear after a surgical action is performed.</p>
      </div>
    )
  }

  const expl = result.explanation

  return (
    <div className="animate-slide-in">
      <div className="p-3.5 border-b border-[#E8E5E3]">
        <p className="text-[11px] font-semibold text-[#74747D] uppercase tracking-wider mb-1.5">Explanation Summary</p>
        <p className="text-xs text-[#25252B] leading-relaxed">{expl.primary_explanation}</p>
      </div>

      <div className="px-3.5 py-2.5 bg-[#FAF9F7] border-b border-[#E8E5E3]">
        <p className="text-xs font-mono text-[#762D46]">{expl.action_summary}</p>
      </div>

      {expl.structure_analysis?.length > 0 && (
        <div className="p-3.5 border-b border-[#E8E5E3]">
          <p className="text-[11px] font-semibold text-[#74747D] uppercase tracking-wider mb-2">
            Structure Analysis
          </p>
          <div className="space-y-2">
            {expl.structure_analysis.map((s, i) => (
              <div key={i} className="bg-[#FAF9F7] rounded-lg p-2.5 border border-[#E8E5E3]">
                <p className="text-xs font-semibold text-[#25252B] mb-0.5">{s.structure}</p>
                <p className="text-xs text-[#74747D] mb-1">{s.why_dangerous}</p>
                <div className="flex justify-between">
                  <span className="text-[11px] font-mono text-[#74747D]">{s.distance}</span>
                  <span
                    className={`text-[11px] font-semibold capitalize ${
                      s.severity === 'critical' ? 'text-[#C43D45]' :
                      s.severity === 'high' ? 'text-[#C58A28]' : 'text-[#21845A]'
                    }`}
                  >
                    {s.severity}
                  </span>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {expl.safer_alternatives?.length > 0 && (
        <div className="p-3.5 border-b border-[#E8E5E3]">
          <p className="text-[11px] font-semibold text-[#74747D] uppercase tracking-wider mb-2">
            Safer Alternatives
          </p>
          <div className="space-y-1.5">
            {expl.safer_alternatives.map((alt, i) => (
              <div key={i} className="flex gap-2">
                <div className="w-1.5 h-1.5 rounded-full bg-[#21845A] mt-1.5 flex-shrink-0" />
                <p className="text-xs text-[#25252B] leading-relaxed">{alt}</p>
              </div>
            ))}
          </div>
        </div>
      )}

      {expl.patient_risk_factors?.length > 0 && (
        <div className="p-3.5 border-b border-[#E8E5E3]">
          <p className="text-[11px] font-semibold text-[#74747D] uppercase tracking-wider mb-2">
            Patient Risk Factors
          </p>
          <div className="space-y-1.5">
            {expl.patient_risk_factors.map((f, i) => (
              <div key={i} className="flex gap-2">
                <div className="w-1.5 h-1.5 rounded-full bg-[#C58A28] mt-1.5 flex-shrink-0" />
                <p className="text-xs text-[#25252B] leading-relaxed">{f}</p>
              </div>
            ))}
          </div>
        </div>
      )}

      {expl.reasoning_chain?.length > 0 && (
        <div className="p-3.5">
          <button
            type="button"
            onClick={() => setShowChain((c) => !c)}
            className="flex items-center justify-between w-full text-[11px] font-semibold text-[#74747D] hover:text-[#25252B] uppercase tracking-wider mb-2"
          >
            <span>Agent Reasoning Chain</span>
            <ChevronDown className={`w-3.5 h-3.5 transition-transform ${showChain ? 'rotate-180' : ''}`} aria-hidden="true" />
          </button>
          {showChain && (
            <div className="pt-1">
              {expl.reasoning_chain.map((step) => (
                <Step key={step.step} step={step} />
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  )
}
