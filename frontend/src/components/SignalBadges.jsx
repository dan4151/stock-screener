import React from 'react'
import { TrendingUp, TrendingDown, Minus } from 'lucide-react'

const DIRECTION_STYLE = {
  bullish: { bg: '#00e89d15', border: '#00e89d40', text: '#00e89d', Icon: TrendingUp },
  bearish: { bg: '#ff4d6a15', border: '#ff4d6a40', text: '#ff4d6a', Icon: TrendingDown },
  neutral: { bg: '#8892a420', border: '#8892a440', text: '#8892a4', Icon: Minus },
}

export function SignalBadge({ signal, expanded = false }) {
  const style = DIRECTION_STYLE[signal.direction] || DIRECTION_STYLE.neutral
  const { Icon } = style

  return (
    <div
      className="rounded-lg p-3 border"
      style={{ background: style.bg, borderColor: style.border }}
    >
      <div className="flex items-start gap-2">
        <Icon size={14} style={{ color: style.text, marginTop: 2, flexShrink: 0 }} />
        <div className="min-w-0">
          <div className="text-sm font-medium" style={{ color: style.text }}>
            {signal.label}
          </div>
          {expanded && signal.explanation && (
            <div className="text-xs text-muted mt-1 leading-relaxed">
              {signal.explanation}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}

export function SignalList({ signals, limit = null }) {
  const displaySignals = limit ? signals.slice(0, limit) : signals
  const remaining = limit && signals.length > limit ? signals.length - limit : 0

  return (
    <div className="space-y-2">
      {displaySignals.map((s, i) => (
        <SignalBadge key={i} signal={s} expanded />
      ))}
      {remaining > 0 && (
        <div className="text-xs text-muted text-center py-1">+{remaining} more signals</div>
      )}
    </div>
  )
}

// Compact inline badges for table row
export function InlineSignals({ bullishCount, bearishCount }) {
  return (
    <div className="flex items-center gap-1.5">
      {bullishCount > 0 && (
        <span className="flex items-center gap-0.5 text-xs font-mono px-1.5 py-0.5 rounded"
          style={{ background: '#00e89d15', color: '#00e89d' }}>
          <TrendingUp size={10} />
          {bullishCount}
        </span>
      )}
      {bearishCount > 0 && (
        <span className="flex items-center gap-0.5 text-xs font-mono px-1.5 py-0.5 rounded"
          style={{ background: '#ff4d6a15', color: '#ff4d6a' }}>
          <TrendingDown size={10} />
          {bearishCount}
        </span>
      )}
    </div>
  )
}
