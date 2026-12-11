import React, { useState, useCallback, useEffect, useRef } from 'react'
import { surgisimAPI, getStoredToken, setStoredToken, setUnauthorizedHandler } from './utils/api'
import LoginView from './components/LoginView'
import Header from './components/Header'
import QnxSafetyBanner from './components/QnxSafetyBanner'
import SessionManager from './components/SessionManager'
import Sidebar from './components/Sidebar'
import OrganViewer from './components/OrganViewer'
import RiskPanel from './components/RiskPanel'
import CompliancePanel from './components/CompliancePanel'
import ExplanationPanel from './components/ExplanationPanel'
import AuditLog from './components/AuditLog'
import ReportModal from './components/ReportModal'
import AgentPipeline from './components/AgentPipeline'
import StatusBar from './components/StatusBar'

export default function App() {
  const [user, setUser] = useState(null)
  const [authChecked, setAuthChecked] = useState(false)
  const [activeView, setActiveView] = useState('workspace')

  const [sessions, setSessions] = useState([])
  const [organs, setOrgans] = useState([])
  const [organsError, setOrgansError] = useState(null)
  const [activeSessionId, setActiveSessionId] = useState(null)

  const [patientData, setPatientData] = useState(null)
  const [anatomyModel, setAnatomyModel] = useState(null)
  const [lastResult, setLastResult] = useState(null)
  const [auditLog, setAuditLog] = useState([])
  const [healthData, setHealthData] = useState(null)
  const [systemEvents, setSystemEvents] = useState([])

  const [activeTab, setActiveTab] = useState('risk')
  const [loading, setLoading] = useState(false)
  const [showReport, setShowReport] = useState(false)
  const [report, setReport] = useState(null)
  const [error, setError] = useState(null)
  const [pipelineActive, setPipelineActive] = useState(false)
  const [actionCount, setActionCount] = useState(0)

  const pendingRef = useRef(false)
  const activeSessionRef = useRef(null)
  const requestGenRef = useRef(0)

  const clearSessionState = useCallback(() => {
    setPatientData(null)
    setAnatomyModel(null)
    setLastResult(null)
    setAuditLog([])
    setActionCount(0)
    setReport(null)
    setShowReport(false)
  }, [])

  const handleLogout = useCallback(() => {
    requestGenRef.current += 1
    setStoredToken(null)
    setUser(null)
    setSessions([])
    setOrgans([])
    setOrgansError(null)
    setActiveSessionId(null)
    activeSessionRef.current = null
    clearSessionState()
    setError(null)
  }, [clearSessionState])

  useEffect(() => {
    setUnauthorizedHandler(handleLogout)
  }, [handleLogout])

  const loadWorkspaceData = useCallback(async (preferredSessionId = null) => {
    const gen = ++requestGenRef.current
    const [healthRes, organsRes, sessRes] = await Promise.all([
      surgisimAPI.healthCheck().catch((e) => ({ data: { status: 'unhealthy', error: e.message } })),
      surgisimAPI.listOrgans().then((r) => ({ ...r, failed: false })).catch((e) => ({ data: { organs: [] }, failed: true, error: e.message })),
      surgisimAPI.listSessions().catch(() => ({ data: { sessions: [] } })),
    ])
    if (requestGenRef.current !== gen) return
    setHealthData(healthRes.data)
    setOrgans(organsRes.data?.organs || [])
    setOrgansError(organsRes.failed ? `Failed to load organ catalog: ${organsRes.error || 'unknown error'}` : null)
    const list = sessRes.data?.sessions || []
    setSessions(list)

    const targetId = preferredSessionId || list[0]?.session_id || null
    if (targetId) {
      activeSessionRef.current = targetId
      setActiveSessionId(targetId)
      const [detRes, logRes] = await Promise.all([
        surgisimAPI.getSession(targetId),
        surgisimAPI.getAuditLog(targetId),
      ])
      if (requestGenRef.current === gen && activeSessionRef.current === targetId) {
        setPatientData(detRes.data.patient_profile || detRes.data)
        setAnatomyModel(detRes.data.anatomy_model || null)
        setActionCount(detRes.data.action_counter || 0)
        setAuditLog(logRes.data?.entries || [])
      }
    }
  }, [])

  // Restore authenticated session ONLY if valid JWT is present in sessionStorage (never auto-login)
  useEffect(() => {
    const token = getStoredToken()
    if (!token) {
      setAuthChecked(true)
      return
    }
    surgisimAPI
      .me()
      .then(async (res) => {
        setUser(res.data)
        await loadWorkspaceData()
      })
      .catch(() => {
        setStoredToken(null)
        setUser(null)
      })
      .finally(() => setAuthChecked(true))
  }, [loadWorkspaceData])

  const handleLogin = useCallback(async (username, password) => {
    const res = await surgisimAPI.login(username, password)
    setStoredToken(res.data.access_token)
    const meRes = await surgisimAPI.me()
    setUser(meRes.data)
    setError(null)
    await loadWorkspaceData()
  }, [loadWorkspaceData])

  const handleSelectSession = useCallback(async (sessionId) => {
    const gen = ++requestGenRef.current
    setLoading(true)
    setError(null)
    clearSessionState()
    activeSessionRef.current = sessionId
    setActiveSessionId(sessionId)
    try {
      const [detRes, logRes] = await Promise.all([
        surgisimAPI.getSession(sessionId),
        surgisimAPI.getAuditLog(sessionId),
      ])
      if (requestGenRef.current !== gen || activeSessionRef.current !== sessionId) return
      setPatientData(detRes.data.patient_profile || detRes.data)
      setAnatomyModel(detRes.data.anatomy_model || null)
      setActionCount(detRes.data.action_counter || 0)
      setAuditLog(logRes.data?.entries || [])
      setActiveView('workspace')
    } catch (e) {
      if (requestGenRef.current === gen) {
        setError(`Failed to load session ${sessionId}: ${e.message}`)
      }
    } finally {
      if (requestGenRef.current === gen) {
        setLoading(false)
      }
    }
  }, [clearSessionState])

  const handleCreateSession = useCallback(async (sessionId, organ, age) => {
    setLoading(true)
    try {
      await surgisimAPI.createSession(sessionId, organ, age)
      await loadWorkspaceData(sessionId)
      setActiveView('workspace')
    } finally {
      setLoading(false)
    }
  }, [loadWorkspaceData])

  const handleDeleteSession = useCallback(async (sessionId) => {
    setLoading(true)
    try {
      await surgisimAPI.deleteSession(sessionId)
      if (activeSessionRef.current === sessionId) {
        clearSessionState()
        setActiveSessionId(null)
        activeSessionRef.current = null
      }
      await loadWorkspaceData()
    } finally {
      setLoading(false)
    }
  }, [clearSessionState, loadWorkspaceData])

  const handleSurgicalAction = useCallback(async (x, y, z) => {
    const sid = activeSessionRef.current
    if (!sid || loading || pendingRef.current) return
    pendingRef.current = true
    setLoading(true)
    setPipelineActive(true)
    setError(null)

    try {
      const res = await surgisimAPI.simulate(x, y, z, 'incision', sid)
      if (activeSessionRef.current !== sid) return
      const result = res.data
      setLastResult(result)
      setActionCount((c) => c + 1)

      const [logRes, healthRes] = await Promise.all([
        surgisimAPI.getAuditLog(sid),
        surgisimAPI.healthCheck().catch((e) => ({ data: { status: 'unhealthy', error: e.message } })),
      ])
      if (activeSessionRef.current !== sid) return
      setAuditLog(logRes.data?.entries || [])
      setHealthData(healthRes.data)

      if (result.compliance_status === 'BLOCKED' || result.compliance_status === 'FAIL_CLOSED' || result.compliance_status === 'FLAGGED') {
        setActiveTab('compliance')
      } else {
        setActiveTab('risk')
      }
    } catch (e) {
      setError(`Simulation failed: ${e.message}`)
    } finally {
      setLoading(false)
      pendingRef.current = false
      setTimeout(() => setPipelineActive(false), 1800)
    }
  }, [loading])

  const handleOpenReport = useCallback(async () => {
    const sid = activeSessionRef.current
    if (!sid) return
    try {
      const res = await surgisimAPI.getReport(sid)
      setReport(res.data)
      setShowReport(true)
    } catch (e) {
      setError(`Report error: ${e.message}`)
    }
  }, [])

  const handleReset = useCallback(async () => {
    const sid = activeSessionRef.current
    if (!sid || loading) return
    setLoading(true)
    try {
      await surgisimAPI.resetSimulation(sid)
      clearSessionState()
      await handleSelectSession(sid)
    } catch (e) {
      setError(`Reset error: ${e.message}`)
    } finally {
      setLoading(false)
    }
  }, [loading, clearSessionState, handleSelectSession])

  const handleSelectView = useCallback(async (view) => {
    setActiveView(view)
    if (view === 'diagnostics') {
      try {
        const [h, se] = await Promise.all([
          surgisimAPI.healthCheck().catch((e) => ({ data: { status: 'unhealthy', error: e.message } })),
          surgisimAPI.getSystemEvents().catch(() => ({ data: { events: [] } })),
        ])
        setHealthData(h.data)
        setSystemEvents(se.data?.events || [])
      } catch {
        // Ignore transient diagnostics fetch error
      }
    }
  }, [])

  if (!authChecked) {
    return (
      <div className="min-h-screen bg-slate-100 flex items-center justify-center text-xs font-mono text-slate-500">
        Verifying session...
      </div>
    )
  }

  if (!user) {
    return <LoginView onLoginSuccess={handleLogin} />
  }

  const perms = new Set(user.permissions || [])

  return (
    <div className="flex flex-col h-screen bg-slate-100 overflow-hidden select-none">
      <Header
        user={user}
        activeView={activeView}
        onSelectView={handleSelectView}
        patientData={patientData}
        actionCount={actionCount}
        onReport={handleOpenReport}
        onReset={handleReset}
        onLogout={handleLogout}
        loading={loading}
      />

      <QnxSafetyBanner healthData={healthData} lastResult={lastResult} />

      {error && (
        <div role="alert" className="bg-red-50 border-b border-red-200 px-4 py-2 flex items-center justify-between flex-shrink-0">
          <span className="text-xs text-red-700 font-medium">{error}</span>
          <button type="button" onClick={() => setError(null)} className="text-xs text-red-500 hover:text-red-700 ml-4">
            Dismiss
          </button>
        </div>
      )}

      {activeView === 'sessions' && (
        <div className="flex-1 overflow-y-auto">
          <SessionManager
            sessions={sessions}
            organs={organs}
            organsError={organsError}
            activeSessionId={activeSessionId}
            canCreate={perms.has('session:create')}
            canDelete={perms.has('session:delete')}
            onSelectSession={handleSelectSession}
            onCreateSession={handleCreateSession}
            onDeleteSession={handleDeleteSession}
            loading={loading}
          />
        </div>
      )}

      {activeView === 'diagnostics' && (
        <div className="flex-1 overflow-y-auto p-4 max-w-4xl mx-auto w-full space-y-4">
          <div className="bg-white border border-slate-200 rounded-lg p-4">
            <h2 className="text-sm font-bold text-slate-800 mb-2">System Health &amp; Telemetry</h2>
            <pre className="text-xs font-mono bg-slate-50 p-3 rounded border border-slate-200 overflow-x-auto">
              {JSON.stringify(healthData, null, 2)}
            </pre>
          </div>
          <div className="bg-white border border-slate-200 rounded-lg p-4">
            <h2 className="text-sm font-bold text-slate-800 mb-2">Recent System &amp; Security Events</h2>
            <div className="divide-y divide-slate-100 text-xs">
              {systemEvents.map((ev) => (
                <div key={ev.id} className="py-2 flex justify-between gap-3">
                  <div>
                    <span className="font-mono font-semibold text-slate-700">[{ev.source}] {ev.event_type}</span>
                    <span className="ml-2 text-slate-500">corr: {ev.correlation_id}</span>
                  </div>
                  <span className="font-mono text-slate-400">{ev.severity}</span>
                </div>
              ))}
              {systemEvents.length === 0 && <p className="text-slate-400 py-2">No system events logged.</p>}
            </div>
          </div>
        </div>
      )}

      {activeView === 'workspace' && (
        <div className="flex flex-col lg:flex-row flex-1 min-h-0 overflow-y-auto lg:overflow-hidden">
          <Sidebar patientData={patientData} anatomyModel={anatomyModel} lastResult={lastResult} />

          <div className="flex flex-col flex-1 min-w-0 relative">
            <div className="flex-1 min-h-[320px] lg:min-h-0 relative">
              {anatomyModel ? (
                <OrganViewer
                  anatomyModel={anatomyModel}
                  onAction={perms.has('simulate:execute') ? handleSurgicalAction : () => {}}
                  lastResult={lastResult}
                  loading={loading}
                />
              ) : (
                <div className="flex flex-col items-center justify-center h-full text-center p-6">
                  <p className="text-sm font-semibold text-slate-700 mb-1">No Active Simulation Session</p>
                  <p className="text-xs text-slate-500 mb-3">Select or create a session from the Sessions tab.</p>
                  <button
                    type="button"
                    onClick={() => setActiveView('sessions')}
                    className="px-3 py-1.5 text-xs font-semibold text-white bg-blue-700 rounded hover:bg-blue-800"
                  >
                    Open Sessions
                  </button>
                </div>
              )}
            </div>
            <AgentPipeline active={pipelineActive} lastResult={lastResult} />
          </div>

          <div className="w-full lg:w-80 flex-shrink-0 bg-white border-t lg:border-t-0 lg:border-l border-[#E8E5E3] flex flex-col min-h-[280px] lg:min-h-0">
            <div className="flex border-b border-[#E8E5E3] flex-shrink-0 bg-[#FAF9F7]">
              {[
                { id: 'risk', label: 'Risk' },
                { id: 'compliance', label: 'Compliance' },
                { id: 'explain', label: 'AI Reasoning' },
                { id: 'audit', label: `Audit (${auditLog.filter((e) => e.compliance_decision).length})` },
              ].map((t) => (
                <button
                  key={t.id}
                  type="button"
                  onClick={() => setActiveTab(t.id)}
                  className={`flex-1 py-2.5 text-xs font-medium transition-colors border-b-2 ${
                    activeTab === t.id
                      ? 'border-[#762D46] text-[#762D46] bg-white font-semibold'
                      : 'border-transparent text-[#74747D] hover:text-[#25252B]'
                  }`}
                >
                  {t.label}
                </button>
              ))}
            </div>

            <div className="flex-1 overflow-y-auto min-h-0">
              {activeTab === 'risk' && <RiskPanel result={lastResult} />}
              {activeTab === 'compliance' && <CompliancePanel result={lastResult} />}
              {activeTab === 'explain' && <ExplanationPanel result={lastResult} />}
              {activeTab === 'audit' && <AuditLog entries={auditLog} />}
            </div>
          </div>
        </div>
      )}

      <StatusBar lastResult={lastResult} actionCount={actionCount} />

      {showReport && report && <ReportModal report={report} onClose={() => setShowReport(false)} />}
    </div>
  )
}
