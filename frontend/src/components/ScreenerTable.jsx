import React, { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { ChevronUp, ChevronDown, AlertTriangle, Star, StarOff } from 'lucide-react'
import { InlineSignals } from './SignalBadges.jsx'

function scoreColor(score) {
  if (score == null) return '#8892a4'
  if (score >= 70) return '#00e89d'
  if (score >= 50) return '#ffd866'
  return '#ff4d6a'
}

function ScoreBar({ value }) {
  const color = scoreColor(value)
  return (
    <div className="flex items-center gap-2">
      <div className="w-16 h-1.5 rounded-full bg-border">
        <div
          className="h-1.5 rounded-full transition-all"
          style={{ width: `${value || 0}%`, background: color }}
        />
      </div>
      <span className="font-mono text-sm w-8 text-right" style={{ color }}>
        {value != null ? Math.round(value) : '—'}
      </span>
    </div>
  )
}

function formatCap(cap) {
  if (!cap) return '—'
  if (cap >= 1e9) return `$${(cap / 1e9).toFixed(1)}B`
  return `$${(cap / 1e6).toFixed(0)}M`
}

const COLUMNS = [
  { key: 'rank', label: '#', sortable: false, width: 'w-8' },
  { key: 'ticker', label: 'Ticker', sortable: true },
  { key: 'sector', label: 'Sector', sortable: false },
  { key: 'market_cap', label: 'Cap', sortable: true },
  { key: 'composite_score', label: 'Score', sortable: true },
  { key: 'momentum_score', label: 'Momentum', sortable: true },
  { key: 'revision_score', label: 'Revisions', sortable: true },
  { key: 'insider_score', label: 'Insider', sortable: true },
  { key: 'risk_score', label: 'Risk', sortable: true },
  { key: 'signals', label: 'Signals', sortable: false },
  { key: 'flags', label: 'Flags', sortable: false },
  { key: 'watchlist', label: '', sortable: false },
]

export default function ScreenerTable({ stocks, watchlist, onWatchlistToggle }) {
  const navigate = useNavigate()
  const [sortKey, setSortKey] = useState('composite_score')
  const [sortDir, setSortDir] = useState('desc')

  const handleSort = (key) => {
    if (sortKey === key) {
      setSortDir(d => d === 'desc' ? 'asc' : 'desc')
    } else {
      setSortKey(key)
      setSortDir('desc')
    }
  }

  const sorted = [...(stocks || [])].sort((a, b) => {
    const av = a[sortKey] ?? -Infinity
    const bv = b[sortKey] ?? -Infinity
    return sortDir === 'desc' ? bv - av : av - bv
  })

  const watchlistSet = new Set(watchlist?.map(w => w.ticker) || [])

  return (
    <div className="overflow-x-auto rounded-xl border border-border">
      <table className="w-full text-sm border-collapse">
        <thead>
          <tr style={{ background: '#1e2229', borderBottom: '1px solid #323845' }}>
            {COLUMNS.map(col => (
              <th
                key={col.key}
                className={`text-left px-3 py-3 text-xs uppercase tracking-wider text-muted whitespace-nowrap ${col.sortable ? 'cursor-pointer hover:text-white select-none' : ''} ${col.width || ''}`}
                onClick={() => col.sortable && handleSort(col.key)}
              >
                <span className="flex items-center gap-1">
                  {col.label}
                  {col.sortable && sortKey === col.key && (
                    sortDir === 'desc' ? <ChevronDown size={12} /> : <ChevronUp size={12} />
                  )}
                </span>
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {sorted.map((stock, idx) => {
            const inWL = watchlistSet.has(stock.ticker)
            const riskColor = stock.is_falling_knife ? '#ff4d6a' : stock.risk_flag_count > 2 ? '#ffd866' : null

            return (
              <tr
                key={stock.ticker}
                className="border-b border-border cursor-pointer transition-fast"
                style={{ background: idx % 2 === 0 ? 'transparent' : '#1e222988' }}
                onClick={() => navigate(`/stock/${stock.ticker}`)}
                onMouseEnter={e => e.currentTarget.style.background = '#2e3340'}
                onMouseLeave={e => e.currentTarget.style.background = idx % 2 === 0 ? 'transparent' : '#1e222988'}
              >
                <td className="px-3 py-3 text-muted font-mono text-xs">{idx + 1}</td>
                <td className="px-3 py-3">
                  <div className="font-mono font-semibold text-white">{stock.ticker}</div>
                  <div className="text-xs text-muted truncate max-w-32">{stock.name}</div>
                </td>
                <td className="px-3 py-3">
                  <span className="text-xs text-muted truncate">{stock.sector || '—'}</span>
                </td>
                <td className="px-3 py-3">
                  <span className="font-mono text-xs text-muted">{formatCap(stock.market_cap)}</span>
                </td>
                <td className="px-3 py-3">
                  <ScoreBar value={stock.composite_score} />
                </td>
                <td className="px-3 py-3">
                  <ScoreBar value={stock.momentum_score} />
                </td>
                <td className="px-3 py-3">
                  <ScoreBar value={stock.revision_score} />
                </td>
                <td className="px-3 py-3">
                  <ScoreBar value={stock.insider_score} />
                </td>
                <td className="px-3 py-3">
                  <ScoreBar value={stock.risk_score != null ? 100 - stock.risk_score : null} />
                </td>
                <td className="px-3 py-3">
                  <InlineSignals
                    bullishCount={stock.signal_count || 0}
                    bearishCount={0}
                  />
                </td>
                <td className="px-3 py-3">
                  {stock.risk_flag_count > 0 && (
                    <span className="flex items-center gap-1 text-xs font-mono"
                      style={{ color: riskColor || '#ffd866' }}>
                      <AlertTriangle size={12} />
                      {stock.risk_flag_count}
                    </span>
                  )}
                </td>
                <td className="px-3 py-3" onClick={e => e.stopPropagation()}>
                  <button
                    onClick={() => onWatchlistToggle(stock.ticker, inWL)}
                    className="p-1 rounded transition-fast hover:scale-110"
                    style={{ color: inWL ? '#ffd866' : '#8892a4' }}
                    title={inWL ? 'Remove from watchlist' : 'Add to watchlist'}
                  >
                    {inWL ? <Star size={14} fill="#ffd866" /> : <StarOff size={14} />}
                  </button>
                </td>
              </tr>
            )
          })}
          {sorted.length === 0 && (
            <tr>
              <td colSpan={COLUMNS.length} className="px-4 py-12 text-center text-muted">
                No stocks match your filters. Try relaxing the minimum score.
              </td>
            </tr>
          )}
        </tbody>
      </table>
    </div>
  )
}
