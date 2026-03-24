import React, { useState } from 'react'
import { AlertTriangle, ChevronDown, ChevronUp } from 'lucide-react'

function flagSeverity(flag) {
  const upper = flag.toUpperCase()
  if (upper.startsWith('FALLING KNIFE') || upper.startsWith('HIGH LEVERAGE') || upper.startsWith('REVENUE DECLINE')) {
    return 'high'
  }
  if (upper.startsWith('HIGH SHORT') || upper.startsWith('DEEP DRAWDOWN') || upper.startsWith('CASH BURN')) {
    return 'high'
  }
  return 'medium'
}

function flagTitle(flag) {
  const colon = flag.indexOf(':')
  return colon > 0 ? flag.slice(0, colon) : flag
}

function flagBody(flag) {
  const colon = flag.indexOf(':')
  return colon > 0 ? flag.slice(colon + 1).trim() : ''
}

export default function RiskFlags({ flags }) {
  const [expanded, setExpanded] = useState(false)
  if (!flags || flags.length === 0) return null

  const highSeverity = flags.filter(f => flagSeverity(f) === 'high')
  const medSeverity = flags.filter(f => flagSeverity(f) === 'medium')
  const displayFlags = expanded ? flags : flags.slice(0, 3)

  return (
    <div className="rounded-xl border overflow-hidden" style={{ borderColor: '#ffd86640', background: '#ffd86608' }}>
      <div className="flex items-center gap-2 px-4 py-3" style={{ borderBottom: '1px solid #ffd86620' }}>
        <AlertTriangle size={15} style={{ color: '#ffd866' }} />
        <span className="text-sm font-medium" style={{ color: '#ffd866' }}>
          Risk Flags ({flags.length})
        </span>
        {highSeverity.length > 0 && (
          <span className="ml-auto text-xs px-2 py-0.5 rounded font-medium"
            style={{ background: '#ff4d6a22', color: '#ff4d6a' }}>
            {highSeverity.length} high severity
          </span>
        )}
      </div>
      <div className="p-4 space-y-3">
        {displayFlags.map((flag, i) => {
          const sev = flagSeverity(flag)
          const color = sev === 'high' ? '#ff4d6a' : '#ffd866'
          const title = flagTitle(flag)
          const body = flagBody(flag)
          return (
            <div key={i} className="rounded-lg p-3 border"
              style={{ background: `${color}10`, borderColor: `${color}30` }}>
              <div className="text-xs font-semibold mb-0.5" style={{ color }}>
                {title}
              </div>
              {body && <div className="text-xs text-muted leading-relaxed">{body}</div>}
            </div>
          )
        })}
        {flags.length > 3 && (
          <button
            onClick={() => setExpanded(!expanded)}
            className="flex items-center gap-1 text-xs text-muted hover:text-white w-full justify-center py-1 transition-fast"
          >
            {expanded ? <ChevronUp size={12} /> : <ChevronDown size={12} />}
            {expanded ? 'Show less' : `Show ${flags.length - 3} more`}
          </button>
        )}
      </div>
    </div>
  )
}
