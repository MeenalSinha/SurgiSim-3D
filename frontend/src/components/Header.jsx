import React from 'react'

export default function Header({ patientData, actionCount, onReport, onReset, loading }) {
  const organ = patientData?.organ || patientData?.anatomy_model?.organ || '—'
  const patientId = patientData?.patient_id || '—'

  return (
    <header className="flex items-center justify-between px-4 py-2 bg-white border-b border-slate-200 flex-shrink-0">

      {/* Left: branding + patient context */}
      <div className="flex items-center gap-3">
        <div className="flex items-center gap-2">
          <div className="w-7 h-7 bg-blue-700 rounded flex items-center justify-center flex-shrink-0">
            <svg width="15" height="15" viewBox="0 0 15 15" fill="none">
              <circle cx="7.5" cy="7.5" r="5.5" stroke="white" strokeWidth="1.4"/>
              <path d="M7.5 4.5v3.5l2 1.2" stroke="white" strokeWidth="1.4" strokeLinecap="round"/>
            </svg>
          </div>
          <div>
            <h1 className="text-sm font-bold text-slate-900 leading-tight">SurgiSim-3D</h1>
            <p className="text-xs text-slate-400 font-mono leading-tight">Pre-Operative Surgical AI</p>
          </div>
        </div>

        <div className="h-4 w-px bg-slate-200 mx-1" />

        <div className="flex items-center gap-4">
          <div>
            <p className="text-xs text-slate-400 leading-tight">Patient</p>
            <p className="text-xs font-mono font-semibold text-slate-700 leading-tight">{patientId}</p>
          </div>
          <div>
            <p className="text-xs text-slate-400 leading-tight">Organ</p>
            <p className="text-xs font-mono font-semibold text-slate-700 capitalize leading-tight">{organ}</p>
          </div>
          <div>
            <p className="text-xs text-slate-400 leading-tight">Actions</p>
            <p className="text-xs font-mono font-semibold text-blue-700 leading-tight">{actionCount}</p>
          </div>
        </div>
      </div>

      {/* Right: controls + status */}
      <div className="flex items-center gap-2">
        {loading && (
          <div className="flex items-center gap-1.5 text-xs text-blue-600 font-mono mr-1">
            <span className="w-3 h-3 border border-blue-600 border-t-transparent rounded-full animate-spin" />
            Running agents...
          </div>
        )}

        <button
          onClick={onReport}
          disabled={actionCount === 0 || loading}
          className="px-3 py-1.5 text-xs font-medium text-slate-600 bg-slate-100 hover:bg-slate-200 rounded border border-slate-200 disabled:opacity-40 disabled:cursor-not-allowed transition-colors"
        >
          View Report
        </button>

        <button
          onClick={onReset}
          disabled={loading}
          className="px-3 py-1.5 text-xs font-medium text-white bg-blue-700 hover:bg-blue-800 rounded disabled:opacity-60 disabled:cursor-not-allowed transition-colors"
        >
          Reset Session
        </button>

        <div className="flex items-center gap-1.5 ml-1 pl-2 border-l border-slate-200">
          <div className="w-2 h-2 rounded-full bg-green-500" />
          <span className="text-xs text-slate-400 font-mono">7 agents</span>
        </div>
      </div>
    </header>
  )
}
