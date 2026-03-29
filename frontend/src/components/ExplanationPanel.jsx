import React, { useState } from 'react'

function Step({ step }) {
  return (
    <div className="flex gap-2.5 mb-2.5">
      <div className="flex-shrink-0 w-5 h-5 rounded-full bg-blue-700 text-white flex items-center justify-center font-mono text-xs">
        {step.step}
      </div>
      <div className="flex-1 min-w-0">
        <p className="text-xs font-semibold text-slate-700">{step.label}</p>
        <p className="text-xs text-slate-500 leading-relaxed">{step.detail}</p>
      </div>
    </div>
  )
}

export default function ExplanationPanel({ result }) {
  const [showChain, setShowChain] = useState(false)

  if (!result?.explanation) {
    return (
      <div className="p-4 flex flex-col items-center justify-center h-48 text-center">
        <div className="w-10 h-10 rounded-full bg-slate-100 flex items-center justify-center mb-3">
          <svg width="18" height="18" viewBox="0 0 18 18" fill="none">
            <path d="M9 2C5.134 2 2 5.134 2 9s3.134 7 7 7 7-3.134 7-7-3.134-7-7-7z" stroke="#94a3b8" strokeWidth="1.5" />
            <path d="M7 7.5C7 6.119 7.895 5 9 5s2 1.119 2 2.5c0 1-0.667 1.833-2 2.5V11" stroke="#94a3b8" strokeWidth="1.5" strokeLinecap="round" />
            <circle cx="9" cy="13" r="0.75" fill="#94a3b8" />
          </svg>
        </div>
        <p className="text-xs text-slate-400">AI reasoning will appear after a surgical action is performed.</p>
      </div>
    )
  }

  const expl = result.explanation

  return (
    <div className="animate-slide-in">
      {/* Primary explanation */}
      <div className="p-3 border-b border-slate-100">
        <p className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-2">AI Reasoning</p>
        <p className="text-xs text-slate-700 leading-relaxed">{expl.primary_explanation}</p>
      </div>

      {/* Action summary */}
      <div className="px-3 py-2 bg-slate-50 border-b border-slate-100">
        <p className="text-xs font-mono text-slate-500">{expl.action_summary}</p>
      </div>

      {/* Structure analysis */}
      {expl.structure_analysis?.length > 0 && (
        <div className="p-3 border-b border-slate-100">
          <p className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-2">
            Structure Analysis
          </p>
          <div className="space-y-2.5">
            {expl.structure_analysis.map((s, i) => (
              <div key={i} className="bg-slate-50 rounded p-2.5 border border-slate-200">
                <p className="text-xs font-semibold text-slate-700 mb-0.5">{s.structure}</p>
                <p className="text-xs text-slate-500 mb-1">{s.why_dangerous}</p>
                <div className="flex justify-between">
                  <span className="text-xs font-mono text-slate-400">{s.distance}</span>
                  <span className={`text-xs font-medium capitalize ${
                    s.severity === 'critical' ? 'text-red-600' :
                    s.severity === 'high' ? 'text-orange-600' : 'text-yellow-600'
                  }`}>{s.severity}</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Safer alternatives */}
      {expl.safer_alternatives?.length > 0 && (
        <div className="p-3 border-b border-slate-100">
          <p className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-2">
            Safer Alternatives
          </p>
          <div className="space-y-1.5">
            {expl.safer_alternatives.map((alt, i) => (
              <div key={i} className="flex gap-2">
                <div className="w-1.5 h-1.5 rounded-full bg-green-500 mt-1 flex-shrink-0" />
                <p className="text-xs text-slate-600 leading-relaxed">{alt}</p>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Patient risk factors */}
      {expl.patient_risk_factors?.length > 0 && (
        <div className="p-3 border-b border-slate-100">
          <p className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-2">
            Patient Risk Factors
          </p>
          <div className="space-y-1.5">
            {expl.patient_risk_factors.map((f, i) => (
              <div key={i} className="flex gap-2">
                <div className="w-1.5 h-1.5 rounded-full bg-orange-400 mt-1 flex-shrink-0" />
                <p className="text-xs text-slate-600 leading-relaxed">{f}</p>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Reasoning chain (collapsible) */}
      {expl.reasoning_chain?.length > 0 && (
        <div className="p-3">
          <button
            onClick={() => setShowChain(c => !c)}
            className="flex items-center justify-between w-full text-xs font-semibold text-slate-400 uppercase tracking-wider mb-2"
          >
            <span>Agent Reasoning Chain</span>
            <svg
              width="12" height="12" viewBox="0 0 12 12" fill="none"
              className={`transition-transform ${showChain ? 'rotate-180' : ''}`}
            >
              <path d="M2 4l4 4 4-4" stroke="#94a3b8" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" />
            </svg>
          </button>
          {showChain && (
            <div className="animate-fade-in">
              {expl.reasoning_chain.map((step, i) => (
                <Step key={i} step={step} />
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  )
}
