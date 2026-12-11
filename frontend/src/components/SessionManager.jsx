import React, { useEffect, useState } from 'react'

export default function SessionManager({
  sessions,
  organs,
  organsError,
  activeSessionId,
  canCreate,
  canDelete,
  onSelectSession,
  onCreateSession,
  onDeleteSession,
  loading,
}) {
  const [newId, setNewId] = useState('')
  const [selectedOrgan, setSelectedOrgan] = useState(organs?.[0]?.id || '')
  const [age, setAge] = useState(54)
  const [err, setErr] = useState(null)

  const hasOrgans = Array.isArray(organs) && organs.length > 0

  useEffect(() => {
    if (hasOrgans && !organs.some((o) => o.id === selectedOrgan)) {
      setSelectedOrgan(organs[0].id)
    } else if (!hasOrgans) {
      setSelectedOrgan('')
    }
  }, [hasOrgans, organs, selectedOrgan])

  const handleCreate = async (e) => {
    e.preventDefault()
    if (!hasOrgans || !selectedOrgan) {
      setErr('Organ catalog is unavailable; cannot create a session.')
      return
    }
    if (!newId.trim()) {
      setErr('Session ID is required.')
      return
    }
    setErr(null)
    try {
      await onCreateSession(newId.trim(), selectedOrgan, Number(age))
      setNewId('')
    } catch (e2) {
      setErr(e2.message || 'Could not create session')
    }
  }

  return (
    <div className="p-4 sm:p-6 max-w-4xl mx-auto space-y-6">
      <div className="bg-white border border-[#E8E5E3] rounded-xl p-5 shadow-sm">
        <h2 className="text-sm font-bold text-[#25252B] mb-3">Simulation Sessions &amp; Synthetic Organs</h2>
        {(err || organsError) && (
          <div role="alert" className="mb-3 p-2.5 bg-[#C43D45]/10 border border-[#C43D45]/30 text-xs text-[#C43D45] rounded-lg">
            {err || organsError}
          </div>
        )}

        {canCreate && (
          <form onSubmit={handleCreate} className="grid grid-cols-1 md:grid-cols-4 gap-3 mb-4 pb-4 border-b border-[#E8E5E3]">
            <div>
              <label htmlFor="new-session-id" className="block text-xs font-medium text-[#74747D] mb-1">
                New Session ID
              </label>
              <input
                id="new-session-id"
                type="text"
                value={newId}
                onChange={(e) => setNewId(e.target.value)}
                placeholder="e.g. LIVER-CASE-01"
                className="w-full px-2.5 py-1.5 text-xs text-[#25252B] border border-[#E8E5E3] rounded-lg focus:border-[#762D46] focus:outline-none"
              />
            </div>
            <div>
              <label htmlFor="organ-select" className="block text-xs font-medium text-[#74747D] mb-1">
                Synthetic Organ
              </label>
              <select
                id="organ-select"
                value={selectedOrgan}
                onChange={(e) => setSelectedOrgan(e.target.value)}
                disabled={!hasOrgans || loading}
                className="w-full px-2.5 py-1.5 text-xs text-[#25252B] border border-[#E8E5E3] rounded-lg bg-white disabled:bg-[#F6F5F3]"
              >
                {!hasOrgans ? (
                  <option value="">Organ catalog unavailable</option>
                ) : (
                  organs.map((o) => (
                    <option key={o.id} value={o.id}>
                      {o.name || o.id} ({o.zone_count ?? '—'} zones)
                    </option>
                  ))
                )}
              </select>
            </div>
            <div>
              <label htmlFor="patient-age" className="block text-xs font-medium text-slate-600 mb-1">
                Synthetic Age
              </label>
              <input
                id="patient-age"
                type="number"
                min={0}
                max={120}
                value={age}
                onChange={(e) => setAge(e.target.value)}
                className="w-full px-2.5 py-1.5 text-xs border border-slate-300 rounded"
              />
            </div>
            <div className="flex items-end">
              <button
                type="submit"
                disabled={loading || !hasOrgans}
                className="w-full py-1.5 px-3 text-xs font-semibold text-white bg-[#762D46] hover:bg-[#5E2236] rounded-lg disabled:opacity-50 transition-colors"
              >
                Create Session
              </button>
            </div>
          </form>
        )}

        <div className="divide-y divide-slate-100">
          {sessions.length === 0 && (
            <p className="text-xs text-slate-400 py-4 text-center">No active sessions found.</p>
          )}
          {sessions.map((s) => (
            <div key={s.session_id} className="py-2.5 flex items-center justify-between gap-4">
              <div>
                <div className="flex items-center gap-2">
                  <span className="text-xs font-mono font-bold text-slate-800">{s.session_id}</span>
                  <span className="text-xs px-1.5 py-0.5 bg-slate-100 text-slate-600 rounded capitalize">
                    {s.organ}
                  </span>
                  {s.session_id === activeSessionId && (
                    <span className="text-xs px-1.5 py-0.5 bg-[#EDE6E9] text-[#762D46] rounded font-medium">
                      Active
                    </span>
                  )}
                </div>
                <p className="text-xs text-[#74747D] font-mono mt-0.5">
                  Actions: {s.action_counter} · Violations: {s.compliance_violations}
                </p>
              </div>
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={() => onSelectSession(s.session_id)}
                  disabled={loading}
                  className="px-2.5 py-1 text-xs font-medium text-[#762D46] bg-[#EDE6E9]/70 hover:bg-[#EDE6E9] rounded-md border border-[#E8E5E3] transition-colors"
                >
                  Open
                </button>
                {canDelete && (
                  <button
                    type="button"
                    onClick={() => onDeleteSession(s.session_id)}
                    disabled={loading}
                    className="px-2.5 py-1 text-xs font-medium text-[#C43D45] bg-[#C43D45]/10 hover:bg-[#C43D45]/15 rounded-md border border-[#C43D45]/25 transition-colors"
                  >
                    Delete
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}
