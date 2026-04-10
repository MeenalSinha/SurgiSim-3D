import React, { useState, useCallback, useEffect, useRef } from 'react'
import { surgisimAPI } from './utils/api'
import Header from './components/Header'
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
  const [patientData, setPatientData]   = useState(null)
  const [anatomyModel, setAnatomyModel] = useState(null)
  const [lastResult, setLastResult]     = useState(null)
  const [auditLog, setAuditLog]         = useState([])
  const [activeTab, setActiveTab]       = useState('risk')
  const [loading, setLoading]           = useState(false)
  const [initializing, setInitializing] = useState(true)
  const [showReport, setShowReport]     = useState(false)
  const [report, setReport]             = useState(null)
  const [error, setError]               = useState(null)
  const [pipelineActive, setPipelineActive] = useState(false)
  const [actionCount, setActionCount]   = useState(0)

  // Prevent double-click race condition
  const pendingRef = useRef(false)

  // ── Load demo patient on mount ──────────────────────────────────────────────
  useEffect(() => {
    const init = async () => {
      try {
        // Initialize session (Production initialization flow)
        const demoUser = import.meta.env.VITE_DEMO_USER || 'admin'
        const demoPass = import.meta.env.VITE_DEMO_PASS || 'surgisim_admin'
        
        const loginRes = await surgisimAPI.login(demoUser, demoPass)
        localStorage.setItem('surgisim_token', loginRes.data.access_token)

        const res = await surgisimAPI.loadDemoPatient()
        setPatientData(res.data)
        setAnatomyModel(res.data.anatomy_model)
        setError(null)
      } catch (e) {
        setError(
          e.message.includes('Network')
            ? 'Backend not reachable on port 8000. Ensure SurgiSim server is running.'
            : `Initialization failed: ${e.message}`
        )
      } finally {
        setInitializing(false)
      }
    }
    init()
  }, [])

  // ── Core surgical action handler ────────────────────────────────────────────
  const handleSurgicalAction = useCallback(async (x, y, z) => {
    if (loading || pendingRef.current) return
    pendingRef.current = true
    setLoading(true)
    setPipelineActive(true)
    setError(null)

    try {
      const res = await surgisimAPI.simulate(x, y, z)
      const result = res.data
      setLastResult(result)
      setActionCount(c => c + 1)

      // Fetch updated structured audit log
      const logRes = await surgisimAPI.getAuditLog()
      setAuditLog(logRes.data.entries || [])

      // Auto-navigate panel based on compliance outcome
      if (result.compliance_status === 'BLOCKED') {
        setActiveTab('compliance')
      } else if (result.compliance_status === 'FLAGGED') {
        setActiveTab('compliance')
      } else {
        setActiveTab('risk')
      }
    } catch (e) {
      setError(`Simulation failed: ${e.message}`)
    } finally {
      setLoading(false)
      pendingRef.current = false
      setTimeout(() => setPipelineActive(false), 2200)
    }
  }, [loading])

  // ── Report ──────────────────────────────────────────────────────────────────
  const handleOpenReport = useCallback(async () => {
    try {
      const res = await surgisimAPI.getReport()
      setReport(res.data)
      setShowReport(true)
    } catch (e) {
      setError(`Report generation failed: ${e.message}`)
    }
  }, [])

  // ── Reset ───────────────────────────────────────────────────────────────────
  const handleReset = useCallback(async () => {
    try {
      setLoading(true)
      await surgisimAPI.resetSimulation()
      const res = await surgisimAPI.loadDemoPatient()
      setPatientData(res.data)
      setAnatomyModel(res.data.anatomy_model)
      setLastResult(null)
      setAuditLog([])
      setActionCount(0)
      setReport(null)
      setShowReport(false)
      setActiveTab('risk')
      setError(null)
    } catch (e) {
      setError(`Reset failed: ${e.message}`)
    } finally {
      setLoading(false)
    }
  }, [])

  // ── Init screen ─────────────────────────────────────────────────────────────
  if (initializing) {
    return (
      <div className="flex items-center justify-center h-screen bg-slate-50">
        <div className="text-center">
          <div className="w-8 h-8 border-2 border-blue-700 border-t-transparent rounded-full animate-spin mx-auto mb-3" />
          <p className="text-sm text-slate-600 font-mono">Initializing SurgiSim-3D...</p>
          <p className="text-xs text-slate-400 mt-1">Loading patient profile and anatomy model</p>
        </div>
      </div>
    )
  }

  const tabs = [
    { id: 'risk',        label: 'Risk' },
    { id: 'compliance',  label: 'Compliance' },
    { id: 'explanation', label: 'Reasoning' },
    { id: 'audit',       label: 'Audit' },
  ]

  return (
    <div className="flex flex-col h-screen bg-slate-50 overflow-hidden">
      <Header
        patientData={patientData}
        actionCount={actionCount}
        onReport={handleOpenReport}
        onReset={handleReset}
        loading={loading}
      />

      {/* Error banner */}
      {error && (
        <div className="bg-red-50 border-b border-red-200 px-4 py-2 flex items-center justify-between gap-2 flex-shrink-0">
          <div className="flex items-center gap-2">
            <span className="w-2 h-2 rounded-full bg-red-500 flex-shrink-0" />
            <p className="text-xs text-red-700 font-mono">{error}</p>
          </div>
          <button
            onClick={() => setError(null)}
            className="text-red-400 hover:text-red-600 flex-shrink-0"
          >
            <svg width="12" height="12" viewBox="0 0 12 12" fill="none">
              <path d="M2 2l8 8M10 2l-8 8" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round"/>
            </svg>
          </button>
        </div>
      )}

      <div className="flex flex-1 overflow-hidden">
        {/* Left sidebar */}
        <Sidebar patientData={patientData} anatomyModel={anatomyModel} />

        {/* Center — 3D viewer */}
        <div className="flex flex-col flex-1 overflow-hidden min-w-0">
          <AgentPipeline active={pipelineActive} result={lastResult} />
          <div className="flex-1 relative overflow-hidden">
            <OrganViewer
              anatomyModel={anatomyModel}
              onAction={handleSurgicalAction}
              lastResult={lastResult}
              loading={loading}
            />
          </div>
          <StatusBar lastResult={lastResult} loading={loading} actionCount={actionCount} />
        </div>

        {/* Right panel — analysis tabs */}
        <div className="w-80 flex-shrink-0 flex flex-col border-l border-slate-200 bg-white overflow-hidden">
          {/* Tab bar */}
          <div className="flex border-b border-slate-200 bg-slate-50 flex-shrink-0">
            {tabs.map(tab => (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                className={`flex-1 py-2 text-xs font-medium border-b-2 transition-colors relative ${
                  activeTab === tab.id
                    ? 'border-blue-700 text-blue-700 bg-white'
                    : 'border-transparent text-slate-500 hover:text-slate-700'
                }`}
              >
                {tab.label}
                {/* Alert dot for blocked compliance */}
                {tab.id === 'compliance' && lastResult?.compliance_status === 'BLOCKED' && (
                  <span className="ml-1 inline-block w-1.5 h-1.5 rounded-full bg-red-500 animate-pulse" />
                )}
              </button>
            ))}
          </div>

          {/* Tab content */}
          <div className="flex-1 overflow-y-auto">
            {activeTab === 'risk'        && <RiskPanel result={lastResult} />}
            {activeTab === 'compliance'  && <CompliancePanel result={lastResult} />}
            {activeTab === 'explanation' && <ExplanationPanel result={lastResult} />}
            {activeTab === 'audit'       && <AuditLog entries={auditLog} />}
          </div>
        </div>
      </div>

      {showReport && report && (
        <ReportModal report={report} onClose={() => setShowReport(false)} />
      )}
    </div>
  )
}
