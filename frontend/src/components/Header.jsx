import React from 'react'
import { Activity, FolderKanban, ShieldAlert, FileText, RotateCcw, LogOut } from 'lucide-react'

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
    <header className="flex flex-wrap items-center justify-between px-4 py-2.5 bg-white border-b border-[#E8E5E3] flex-shrink-0 gap-3">
      <div className="flex flex-wrap items-center gap-3">
        <div className="flex items-center gap-2.5">
          <div className="w-8 h-8 bg-[#762D46] rounded-lg flex items-center justify-center flex-shrink-0">
            <Activity className="w-4 h-4 text-white" aria-hidden="true" />
          </div>
          <div>
            <h1 className="text-sm font-bold text-[#25252B] leading-tight tracking-tight">SurgiSim-RT</h1>
            <p className="text-[11px] text-[#74747D] font-mono leading-tight">QNX Safety Workstation</p>
          </div>
        </div>

        <nav aria-label="Primary sections" className="flex items-center gap-1 ml-1 bg-[#F6F5F3] p-1 rounded-lg border border-[#E8E5E3]">
          <button
            type="button"
            onClick={() => onSelectView('workspace')}
            className={`inline-flex items-center gap-1.5 px-2.5 py-1 text-xs font-medium rounded-md transition-colors ${
              activeView === 'workspace'
                ? 'bg-[#762D46] text-white shadow-sm'
                : 'text-[#74747D] hover:text-[#25252B] hover:bg-white'
            }`}
          >
            <Activity className="w-3.5 h-3.5" aria-hidden="true" />
            Workspace
          </button>
          <button
            type="button"
            onClick={() => onSelectView('sessions')}
            className={`inline-flex items-center gap-1.5 px-2.5 py-1 text-xs font-medium rounded-md transition-colors ${
              activeView === 'sessions'
                ? 'bg-[#762D46] text-white shadow-sm'
                : 'text-[#74747D] hover:text-[#25252B] hover:bg-white'
            }`}
          >
            <FolderKanban className="w-3.5 h-3.5" aria-hidden="true" />
            Sessions
          </button>
          {perms.has('system:diagnostics') && (
            <button
              type="button"
              onClick={() => onSelectView('diagnostics')}
              className={`inline-flex items-center gap-1.5 px-2.5 py-1 text-xs font-medium rounded-md transition-colors ${
                activeView === 'diagnostics'
                  ? 'bg-[#762D46] text-white shadow-sm'
                  : 'text-[#74747D] hover:text-[#25252B] hover:bg-white'
              }`}
            >
              <ShieldAlert className="w-3.5 h-3.5" aria-hidden="true" />
              System Health
            </button>
          )}
        </nav>

        <div className="hidden xl:flex items-center gap-4 pl-3 border-l border-[#E8E5E3]">
          <div>
            <p className="text-[11px] text-[#74747D] leading-tight">Session</p>
            <p className="text-xs font-mono font-semibold text-[#25252B] leading-tight">{patientId}</p>
          </div>
          <div>
            <p className="text-[11px] text-[#74747D] leading-tight">Organ</p>
            <p className="text-xs font-mono font-semibold text-[#25252B] capitalize leading-tight">{organ}</p>
          </div>
          <div>
            <p className="text-[11px] text-[#74747D] leading-tight">Actions</p>
            <p className="text-xs font-mono font-semibold text-[#762D46] leading-tight">{actionCount}</p>
          </div>
        </div>
      </div>

      <div className="flex flex-wrap items-center gap-2">
        {loading && (
          <div className="flex items-center gap-1.5 text-xs text-[#762D46] font-mono mr-1">
            <span className="w-3 h-3 border-2 border-[#762D46] border-t-transparent rounded-full animate-spin" />
            Evaluating...
          </div>
        )}

        {perms.has('report:export') && (
          <button
            type="button"
            onClick={onReport}
            disabled={actionCount === 0 || loading}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium text-[#25252B] bg-[#FAF9F7] hover:bg-[#EDE6E9] rounded-lg border border-[#E8E5E3] disabled:opacity-40 transition-colors"
          >
            <FileText className="w-3.5 h-3.5 text-[#762D46]" aria-hidden="true" />
            View Report
          </button>
        )}

        {perms.has('session:create') && (
          <button
            type="button"
            onClick={onReset}
            disabled={loading}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium text-white bg-[#762D46] hover:bg-[#5E2236] rounded-lg disabled:opacity-60 transition-colors"
          >
            <RotateCcw className="w-3.5 h-3.5" aria-hidden="true" />
            Reset Session
          </button>
        )}

        <div className="flex items-center gap-2 ml-1 pl-2.5 border-l border-[#E8E5E3]">
          <span className="text-xs font-mono text-[#25252B]">
            {user?.username}{' '}
            <span className="px-1.5 py-0.5 bg-[#EDE6E9] text-[#762D46] rounded font-medium">{role}</span>
          </span>
          <button
            type="button"
            onClick={onLogout}
            className="inline-flex items-center gap-1 px-2.5 py-1.5 text-xs font-medium text-[#74747D] hover:text-[#C43D45] hover:bg-[#C43D45]/10 rounded-lg border border-[#E8E5E3] transition-colors"
          >
            <LogOut className="w-3.5 h-3.5" aria-hidden="true" />
            Logout
          </button>
        </div>
      </div>
    </header>
  )
}
