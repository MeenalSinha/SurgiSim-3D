import React from 'react'
import { CheckCircle2, AlertCircle, AlertTriangle, XCircle, FileCheck2 } from 'lucide-react'

const STATUS_CONFIG = {
  APPROVED: {
    bg: 'bg-[#21845A]/10',
    border: 'border-[#21845A]/30',
    text: 'text-[#16593D]',
    label: 'Action Approved',
    Icon: CheckCircle2,
  },
  ADVISORY: {
    bg: 'bg-[#C58A28]/10',
    border: 'border-[#C58A28]/30',
    text: 'text-[#7F5612]',
    label: 'Advisory Notice',
    Icon: AlertCircle,
  },
  FLAGGED: {
    bg: 'bg-[#C58A28]/10',
    border: 'border-[#C58A28]/35',
    text: 'text-[#7F5612]',
    label: 'Action Flagged',
    Icon: AlertTriangle,
  },
  BLOCKED: {
    bg: 'bg-[#C43D45]/10',
    border: 'border-[#C43D45]/35',
    text: 'text-[#8E242B]',
    label: 'Action Blocked',
    Icon: XCircle,
  },
  FAIL_CLOSED: {
    bg: 'bg-[#C43D45]/15',
    border: 'border-[#C43D45]/45',
    text: 'text-[#8E242B]',
    label: 'Fail-Closed Halt',
    Icon: XCircle,
  },
}

const SEVERITY_COLORS = {
  CRITICAL: 'text-[#8E242B] bg-[#C43D45]/10',
  HIGH:     'text-[#C43D45] bg-[#C43D45]/10',
  MODERATE: 'text-[#7F5612] bg-[#C58A28]/15',
  LOW:      'text-[#16593D] bg-[#21845A]/10',
}

export default function CompliancePanel({ result }) {
  if (!result) {
    return (
      <div className="p-6 flex flex-col items-center justify-center h-48 text-center">
        <div className="w-10 h-10 rounded-lg bg-[#EDE6E9] flex items-center justify-center mb-3">
          <FileCheck2 className="w-5 h-5 text-[#762D46]" aria-hidden="true" />
        </div>
        <p className="text-xs text-[#74747D]">Compliance results will appear after a surgical action is simulated.</p>
      </div>
    )
  }

  const status = result.compliance_status
  const config = STATUS_CONFIG[status] || STATUS_CONFIG.ADVISORY
  const StatusIcon = config.Icon
  const arb = result.arbitration

  return (
    <div className="animate-slide-in">
      {/* Main status banner */}
      <div className={`m-3 rounded-lg border p-3.5 ${config.bg} ${config.border}`}>
        <div className="flex items-center gap-2 mb-1">
          <StatusIcon className={`w-4 h-4 ${config.text}`} aria-hidden="true" />
          <span className={`text-sm font-bold ${config.text}`}>{config.label}</span>
        </div>
        <p className={`text-xs ${config.text}`}>
          {arb?.arbitration_reason || result.triggered_rules?.[0]?.message || 'Compliance evaluated.'}
        </p>
      </div>

      {/* Can proceed indicator */}
      <div className="px-3 mb-3">
        <div
          className={`flex items-center gap-2 rounded-lg px-3 py-2 border ${
            result.can_proceed ? 'bg-[#21845A]/10 border-[#21845A]/25' : 'bg-[#C43D45]/10 border-[#C43D45]/25'
          }`}
        >
          <span className={`w-2 h-2 rounded-full ${result.can_proceed ? 'bg-[#21845A]' : 'bg-[#C43D45]'}`} />
          <span className={`text-xs font-medium ${result.can_proceed ? 'text-[#16593D]' : 'text-[#8E242B]'}`}>
            {result.can_proceed ? 'Simulated action permitted within safety envelope' : 'Action blocked — must re-approach'}
          </span>
        </div>
      </div>

      {arb && (
        <div className="px-3 mb-3">
          <div className="bg-[#FAF9F7] border border-[#E8E5E3] rounded-lg p-2.5 text-xs space-y-1">
            <div className="flex justify-between">
              <span className="text-[#74747D]">QNX Outcome</span>
              <span className="font-mono font-semibold text-[#25252B]">{arb.qnx_outcome}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-[#74747D]">Analytical Status</span>
              <span className="font-mono text-[#25252B]">{result.analytical_status || status}</span>
            </div>
          </div>
        </div>
      )}

      {/* Triggered rules */}
      {result.triggered_rules?.length > 0 && (
        <div className="px-3 mb-3">
          <p className="text-[11px] font-semibold text-[#74747D] uppercase tracking-wider mb-2">
            Rules Evaluated ({result.triggered_rules.length})
          </p>
          <div className="space-y-2">
            {result.triggered_rules.map((rule, i) => (
              <div key={i} className="bg-[#FAF9F7] border border-[#E8E5E3] rounded-lg p-2.5">
                <div className="flex items-center justify-between mb-1">
                  <span className="text-xs font-mono text-[#762D46] font-medium">{rule.rule_id}</span>
                  <span className={`text-[11px] px-1.5 py-0.5 rounded font-medium ${SEVERITY_COLORS[rule.severity] || 'bg-[#E8E5E3] text-[#25252B]'}`}>
                    {rule.severity}
                  </span>
                </div>
                <p className="text-xs text-[#25252B]">{rule.message}</p>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
