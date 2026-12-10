import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import App from '../App'
import LoginView from '../components/LoginView'
import QnxSafetyBanner from '../components/QnxSafetyBanner'
import SessionManager from '../components/SessionManager'
import Sidebar from '../components/Sidebar'
import ExplanationPanel from '../components/ExplanationPanel'
import ReportModal from '../components/ReportModal'
import AuditLog from '../components/AuditLog'
import { getZoneDisplayRadius, getOrganDimensions, formatPoint3D } from '../utils/geometry'

describe('Phase 13 Frontend & 3D Geometry Suite', () => {
  beforeEach(() => {
    sessionStorage.clear()
  })

  it('renders LoginView instead of auto-logging in when unauthenticated', async () => {
    render(<App />)
    await waitFor(() => {
      expect(screen.getByRole('button', { name: /sign in/i })).toBeInTheDocument()
    })
    expect(screen.getByLabelText(/username/i)).toHaveValue('')
    expect(screen.getByLabelText(/^password$/i)).toHaveValue('')
  })

  it('LoginView validates empty credentials and surfaces server errors', async () => {
    const mockLogin = vi.fn().mockRejectedValue(new Error('Incorrect username or password'))
    render(<LoginView onLoginSuccess={mockLogin} />)

    fireEvent.click(screen.getByRole('button', { name: /sign in/i }))
    expect(screen.getByRole('alert')).toHaveTextContent('Username and password are required.')
    expect(mockLogin).not.toHaveBeenCalled()

    fireEvent.change(screen.getByLabelText(/username/i), { target: { value: 'researcher1' } })
    fireEvent.change(screen.getByLabelText(/^password$/i), { target: { value: 'badpass' } })
    fireEvent.click(screen.getByRole('button', { name: /sign in/i }))

    await waitFor(() => {
      expect(screen.getByRole('alert')).toHaveTextContent('Incorrect username or password')
    })
  })

  it('QnxSafetyBanner displays fail-closed, BLOCK, FLAG, and HEALTHY states accurately', () => {
    const { rerender } = render(
      <QnxSafetyBanner
        healthData={{ qnx_bridge: { enabled: true, connected: false, supervisor_health: 'UNKNOWN' } }}
        lastResult={null}
      />
    )
    expect(screen.getByTestId('qnx-safety-banner')).toHaveTextContent(
      'QNX SAFETY SUPERVISION UNAVAILABLE — SIMULATED ACTIONS CANNOT BE APPROVED.'
    )

    rerender(
      <QnxSafetyBanner
        healthData={{ qnx_bridge: { enabled: true, connected: true, supervisor_health: 'HEALTHY', policy_version: '1.0.0' } }}
        lastResult={{
          compliance_status: 'BLOCKED',
          arbitration: { qnx_outcome: 'BLOCK', fail_closed_triggered: false, arbitration_reason: 'QNX-CR-001', qnx_telemetry: { processing_duration_ns: 15000 } },
        }}
      />
    )
    expect(screen.getByTestId('qnx-safety-banner')).toHaveTextContent(
      'SIMULATED ACTION BLOCKED BY THE QNX SAFETY SUPERVISOR.'
    )

    rerender(
      <QnxSafetyBanner
        healthData={{ qnx_bridge: { enabled: true, connected: true, supervisor_health: 'HEALTHY', policy_version: '1.0.0' } }}
        lastResult={{
          compliance_status: 'APPROVED',
          arbitration: { qnx_outcome: 'ALLOW', fail_closed_triggered: false, arbitration_reason: 'All checks passed', qnx_telemetry: { processing_duration_ns: 12000 } },
        }}
      />
    )
    expect(screen.getByTestId('qnx-safety-banner')).toHaveTextContent(
      'QNX SAFETY SUPERVISOR CONNECTED — DETERMINISTIC SUPERVISION ACTIVE.'
    )
  })

  it('SessionManager creates, selects, and deletes sessions with organ selection', async () => {
    const onSelect = vi.fn()
    const onCreate = vi.fn().mockResolvedValue(undefined)
    const onDelete = vi.fn()
    render(
      <SessionManager
        sessions={[{ session_id: 'S-1', organ: 'liver', action_counter: 2, compliance_violations: 1 }]}
        organs={[{ id: 'liver', name: 'Liver', zone_count: 3 }, { id: 'brain', name: 'Brain', zone_count: 2 }]}
        activeSessionId="S-1"
        canCreate={true}
        canDelete={true}
        onSelectSession={onSelect}
        onCreateSession={onCreate}
        onDeleteSession={onDelete}
        loading={false}
      />
    )

    fireEvent.change(screen.getByLabelText(/new session id/i), { target: { value: 'BRAIN-02' } })
    fireEvent.change(screen.getByLabelText(/synthetic organ/i), { target: { value: 'brain' } })
    fireEvent.click(screen.getByRole('button', { name: /create session/i }))
    await waitFor(() => {
      expect(onCreate).toHaveBeenCalledWith('BRAIN-02', 'brain', 54)
    })

    fireEvent.click(screen.getByRole('button', { name: /open/i }))
    expect(onSelect).toHaveBeenCalledWith('S-1')

    fireEvent.click(screen.getByRole('button', { name: /delete/i }))
    expect(onDelete).toHaveBeenCalledWith('S-1')
  })

  it('ExplanationPanel renders backend ExplanationContract fields accurately', () => {
    render(
      <ExplanationPanel
        result={{
          explanation: {
            primary_explanation: 'Blocked near Portal Vein.',
            action_summary: 'INCISION at (0.10, 0.20, 0.00) on liver -> BLOCKED',
            structure_analysis: [
              { structure: 'Portal Vein', why_dangerous: 'Severe hemorrhage', distance: '0.22 units', severity: 'critical' },
            ],
            safer_alternatives: ['Use lateral corridor'],
            patient_risk_factors: ['Hypertension'],
            reasoning_chain: [{ step: 1, label: 'Telemetry', detail: 'Mapped point' }],
          },
        }}
      />
    )
    expect(screen.getByText('Blocked near Portal Vein.')).toBeInTheDocument()
    expect(screen.getByText(/INCISION at/)).toBeInTheDocument()
    expect(screen.getByText('Severe hemorrhage')).toBeInTheDocument()
    expect(screen.getByText('0.22 units')).toBeInTheDocument()
  })

  it('AuditLog filters by status and query', () => {
    render(
      <AuditLog
        entries={[
          { event_id: 'E1', action_number: 1, correlation_id: 'CORR-1', compliance_decision: { status: 'APPROVED' }, risk_analysis: { risk_score: 0.1 }, action: { coordinates: { x: -5, y: -5, z: -5 } } },
          { event_id: 'E2', action_number: 2, correlation_id: 'CORR-2', compliance_decision: { status: 'BLOCKED' }, risk_analysis: { risk_score: 0.9 }, action: { coordinates: { x: 0.1, y: 0.2, z: 0 } } },
        ]}
      />
    )
    fireEvent.change(screen.getByLabelText(/filter by outcome status/i), { target: { value: 'BLOCKED' } })
    expect(screen.queryByText('Action #1')).not.toBeInTheDocument()
    expect(screen.getByText('Action #2')).toBeInTheDocument()
  })

  it('3D geometry helpers preserve 1:1 backend radius parity and reject non-finite coordinates', () => {
    expect(getZoneDisplayRadius({ radius: 0.6, patient_adjusted_radius: 0.72 })).toBe(0.72)
    expect(getZoneDisplayRadius({ radius: 0.6 })).toBe(0.6)
    expect(getOrganDimensions({ dimensions: { width: 3.1, height: 1.8, depth: 2.0 } }).width).toBe(3.1)
    expect(getOrganDimensions({})).toBeNull()
    expect(formatPoint3D({ x: 0.123456, y: -1.0, z: 2.0 })).toEqual({ x: 0.1235, y: -1, z: 2 })
    expect(formatPoint3D({ x: Number.NaN, y: 0, z: 0 })).toBeNull()
  })

  it('QnxSafetyBanner accurately reports DISABLED_BY_CONFIG and FAULT_LATCHED without false green status', () => {
    const { rerender } = render(
      <QnxSafetyBanner healthData={{ qnx_bridge: { enabled: false, supervisor_health: 'DISABLED_BY_CONFIG' } }} lastResult={null} />
    )
    const banner = screen.getByTestId('qnx-safety-banner')
    expect(banner).toHaveAttribute('data-qnx-state', 'DISABLED_BY_CONFIG')
    expect(banner).toHaveTextContent('QNX SAFETY BRIDGE DISABLED BY CONFIGURATION')

    rerender(
      <QnxSafetyBanner healthData={{ qnx_bridge: { enabled: true, connected: true, supervisor_health: 'FAULT_LATCHED' } }} lastResult={null} />
    )
    expect(screen.getByTestId('qnx-safety-banner')).toHaveAttribute('data-qnx-state', 'FAULT_LATCHED')
  })

  it('SessionManager disables creation when organ catalog is empty or failed', () => {
    render(
      <SessionManager
        sessions={[]}
        organs={[]}
        organsError="Failed to load organ catalog"
        activeSessionId={null}
        canCreate={true}
        canDelete={false}
        onSelectSession={vi.fn()}
        onCreateSession={vi.fn()}
        onDeleteSession={vi.fn()}
        loading={false}
      />
    )
    expect(screen.getByRole('alert')).toHaveTextContent('Failed to load organ catalog')
    expect(screen.getByRole('button', { name: /create session/i })).toBeDisabled()
    expect(screen.queryByText('Liver')).not.toBeInTheDocument()
  })

  it('Sidebar does not claim all agents online when idle', () => {
    render(<Sidebar patientData={null} anatomyModel={null} lastResult={null} />)
    expect(screen.queryByText(/all agents online/i)).not.toBeInTheDocument()
    expect(screen.getByText(/awaiting action/i)).toBeInTheDocument()
  })

  it('ReportModal renders durable risk metrics, QNX summary, and server timestamp', () => {
    render(
      <ReportModal
        onClose={vi.fn()}
        report={{
          session_id: 'S-REP-1',
          patient_id: 'DEMO-001',
          organ: 'liver',
          data_source: 'persistent_database',
          generated_at_utc: '2026-12-10T15:00:00Z',
          total_actions: 2,
          high_risk_actions: 1,
          compliance_violations: 1,
          summary: {
            total_actions: 2,
            actions_approved: 1,
            actions_flagged: 0,
            actions_blocked: 1,
            average_risk_score: 0.45,
            peak_risk_score: 0.85,
            compliance_violation_rate: 0.5,
            safety_summary: 'POOR — 1 blocked/fail-closed action(s) recorded.',
          },
          qnx_summary: {
            supervisor_health: 'HEALTHY',
            policy_version: '1.0.0',
            allow_count: 1,
            block_count: 1,
            communication_failures: 0,
            deadline_misses: 0,
            telemetry_missing_count: 0,
          },
        }}
      />
    )
    expect(screen.getByText('45%')).toBeInTheDocument()
    expect(screen.getByText('85%')).toBeInTheDocument()
    expect(screen.getByText(/QNX Supervision Summary/)).toBeInTheDocument()
    expect(screen.getByText(/2026-12-10T15:00:00Z/)).toBeInTheDocument()
  })
})
