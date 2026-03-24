import React from 'react'

function scoreColor(score) {
  if (score == null) return '#8892a4'
  if (score >= 70) return '#00e89d'
  if (score >= 50) return '#ffd866'
  return '#ff4d6a'
}

function ScoreRing({ score, size = 80 }) {
  const r = (size - 10) / 2
  const circ = 2 * Math.PI * r
  const pct = (score || 0) / 100
  const dash = pct * circ
  const gap = circ - dash
  const color = scoreColor(score)

  return (
    <svg width={size} height={size} style={{ transform: 'rotate(-90deg)' }}>
      <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke="#323845" strokeWidth={8} />
      <circle
        cx={size / 2} cy={size / 2} r={r}
        fill="none"
        stroke={color}
        strokeWidth={8}
        strokeDasharray={`${dash} ${gap}`}
        strokeLinecap="round"
        style={{ transition: 'stroke-dasharray 0.6s ease' }}
      />
    </svg>
  )
}

function SubScoreBar({ label, score, weight }) {
  const color = scoreColor(score)
  return (
    <div className="mb-3">
      <div className="flex justify-between items-center mb-1">
        <span className="text-xs text-muted">{label}</span>
        <div className="flex items-center gap-2">
          {weight && <span className="text-xs text-muted opacity-60">{(weight * 100).toFixed(0)}%</span>}
          <span className="font-mono text-sm font-medium" style={{ color }}>
            {score != null ? Math.round(score) : '—'}
          </span>
        </div>
      </div>
      <div className="h-1.5 rounded-full" style={{ background: '#323845' }}>
        <div
          className="h-1.5 rounded-full transition-all duration-500"
          style={{ width: `${score || 0}%`, background: color }}
        />
      </div>
    </div>
  )
}

export default function ScoreCard({ stock, showDetail = false }) {
  const composite = stock?.composite_score

  return (
    <div className="bg-bg-card rounded-xl p-5 border border-border">
      <div className="flex items-center gap-5 mb-5">
        <div className="relative flex-shrink-0">
          <ScoreRing score={composite} size={88} />
          <div className="absolute inset-0 flex flex-col items-center justify-center">
            <span
              className="font-mono font-bold text-xl leading-none"
              style={{ color: scoreColor(composite) }}
            >
              {composite != null ? Math.round(composite) : '—'}
            </span>
            <span className="text-xs text-muted mt-0.5">score</span>
          </div>
        </div>
        <div>
          <div className="text-sm font-medium text-white mb-0.5">Composite Score</div>
          <div className="text-xs text-muted">
            {composite >= 80 ? 'Strong buy candidate' :
             composite >= 65 ? 'Watch closely' :
             composite >= 50 ? 'Mixed signals' :
             composite >= 35 ? 'Weak setup' : 'Avoid'}
          </div>
          {stock?.is_falling_knife && (
            <div className="mt-1.5 text-xs font-medium px-2 py-0.5 rounded" style={{ background: '#ff4d6a22', color: '#ff4d6a' }}>
              ⚠ Falling knife detected
            </div>
          )}
        </div>
      </div>

      <div className="space-y-0">
        <SubScoreBar label="Earnings Revisions" score={stock?.revision_score} weight={0.30} />
        <SubScoreBar label="Fundamentals" score={stock?.fundamental_score} weight={0.25} />
        <SubScoreBar label="Price Momentum" score={stock?.momentum_score} weight={0.20} />
        <SubScoreBar label="Insider Activity" score={stock?.insider_score} weight={0.15} />
        <SubScoreBar label="Risk (inverted)" score={stock?.risk_score != null ? 100 - stock.risk_score : null} weight={0.10} />
      </div>
    </div>
  )
}
