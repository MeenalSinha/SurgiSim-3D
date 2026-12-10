import React from 'react'

export default function Header({
  user,
  activeView,
  onSelectView,
  patientData,
  actionCount,
  onReport,
  onReset,
  onLogout,
  loading,
}) {
  const organ = patientData?.organ || patientData?.anatomy_model?.organ || '—'
  const patientId = patientData?.patient_id || patientData?.session_id || '—'
  const role = user?.role || 'researcher'
  const perms = new Set(user?.permissions || [])

  return (
    <header className="flex flex-wrap items-center justify-between px-4 py-2 bg-white border-b border-slate-200 flex-shrink-0 gap-2">
      <div className="flex items-center gap-3">
        <div className="flex items-center gap-2">
          <div className="w-7 h-7 bg-blue-700 rounded flex items-center justify-center flex-shrink-0">
            <svg width="15" height="15" viewBox="0 0 15 15" fill="none" aria-hidden="true">
              <circle cx="7.5" cy="7.5" r="5.5" stroke="white" strokeWidth="1.4" />
              <path d="M7.5 4.5v3.5l2 1.2" stroke="white" strokeWidth="1.4" strokeLinecap="round" />
            </svg>
          </div>
          <div>
            <h1 className="text-sm font-bold text-slate-900 leading-tight">SurgiSim-RT</h1>
            <p className="text-xs text-slate-400 font-mono leading-tight">QNX Safety Workstation</p>
          </div>
        </div>

        <nav aria-label="Primary sections" className="flex items-center gap-1 ml-2">
          <button
            type="button"
            onClick={() => onSelectView('workspace')}
            className={`px-2.5 py-1 text-xs font-medium rounded ${
              activeView === 'workspace' ? 'bg-blue-700 text-white' : 'text-slate-600 hover:bg-slate-100'
            }`}
          >
            Workspace
          </button>
          <button
            type="button"
            onClick={() => onSelectView('sessions')}
            className={`px-2.5 py-1 text-xs font-medium rounded ${
              activeView === 'sessions' ? 'bg-blue-700 text-white' : 'text-slate-600 hover:bg-slate-100'
            }`}
          >
            Sessions
          </button>
          {perms.has('system:diagnostics') && (
            <button
              type="button"
              onClick={() => onSelectView('diagnostics')}
              className={`px-2.5 py-1 text-xs font-medium rounded ${
                activeView === 'diagnostics' ? 'bg-blue-700 text-white' : 'text-slate-600 hover:bg-slate-100'
              }`}
            >
              System Health
            </button>
          )}
        </nav>

        <div className="hidden md:flex items-center gap-4 pl-3 border-l border-slate-200">
          <div>
            <p className="text-xs text-slate-400 leading-tight">Session</p>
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

      <div className="flex items-center gap-2">
        {loading && (
          <div className="flex items-center gap-1.5 text-xs text-blue-600 font-mono mr-1">
            <span className="w-3 h-3 border border-blue-600 border-t-transparent rounded-full animate-spin" />
            Evaluating...
          </div>
        )}

        {perms.has('report:export') && (
          <button
            type="button"
            onClick={onReport}
            disabled={actionCount === 0 || loading}
            className="px-3 py-1.5 text-xs font-medium text-slate-600 bg-slate-100 hover:bg-slate-200 rounded border border-slate-200 disabled:opacity-40"
          >
            View Report
          </button>
        )}

        {perms.has('session:create') && (
          <button
            type="button"
            onClick={onReset}
            disabled={loading}
            className="px-3 py-1.5 text-xs font-medium text-white bg-blue-700 hover:bg-blue-800 rounded disabled:opacity-60"
          >
            Reset Session
          </button>
        )}

        <div className="flex items-center gap-2 ml-1 pl-2 border-l border-slate-200">
          <span className="text-xs font-mono text-slate-600">
            {user?.username} <span className="px-1 py-0.5 bg-slate-100 rounded text-slate-500">{role}</span>
          </span>
          <button
            type="button"
            onClick={onLogout}
            className="px-2 py-1 text-xs font-medium text-slate-600 hover:text-red-700 hover:bg-red-50 rounded border border-slate-200"
          >
            Logout
          </button>
        </div>
      </div>
    </header>
  )
}
