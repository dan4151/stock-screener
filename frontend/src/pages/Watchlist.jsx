import React, { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Star, Trash2, Edit2, Check, X, RefreshCw, TrendingUp, TrendingDown } from 'lucide-react'
import { useWatchlist } from '../hooks/useWatchlist.js'
import { useScreener } from '../hooks/useScreener.js'

function pct(v) {
  if (v == null) return null
  const sign = v >= 0 ? '+' : ''
  return `${sign}${(v * 100).toFixed(1)}%`
}

function scoreColor(score) {
  if (score == null) return '#8892a4'
  if (score >= 70) return '#00e89d'
  if (score >= 50) return '#ffd866'
  return '#ff4d6a'
}

function WatchlistCard({ item, stockData, onRemove, onUpdate }) {
  const navigate = useNavigate()
  const [editing, setEditing] = useState(false)
  const [notesDraft, setNotesDraft] = useState(item.notes || '')

  const stock = stockData?.find(s => s.ticker === item.ticker)
  const entryPrice = item.entry_price
  const currentPrice = null // Would need separate endpoint; show from score data context
  const plPct = entryPrice && currentPrice ? (currentPrice - entryPrice) / entryPrice : null
  const composite = stock?.composite_score

  const saveNotes = () => {
    onUpdate(item.ticker, { notes: notesDraft })
    setEditing(false)
  }

  return (
    <div
      className="bg-bg-card border border-border rounded-xl p-5 cursor-pointer hover:border-info transition-fast"
      onClick={() => navigate(`/stock/${item.ticker}`)}
    >
      <div className="flex items-start justify-between mb-3">
        <div>
          <div className="flex items-center gap-2">
            <span className="font-mono font-bold text-lg">{item.ticker}</span>
            {composite != null && (
              <span
                className="text-xs font-mono px-2 py-0.5 rounded"
                style={{ color: scoreColor(composite), background: `${scoreColor(composite)}20` }}
              >
                {Math.round(composite)}
              </span>
            )}
          </div>
          <div className="text-xs text-muted mt-0.5">Added {item.added_date}</div>
        </div>
        <div className="flex items-center gap-2" onClick={e => e.stopPropagation()}>
          <button
            onClick={() => setEditing(!editing)}
            className="p-1.5 rounded-lg text-muted hover:text-white border border-transparent hover:border-border transition-fast"
          >
            <Edit2 size={13} />
          </button>
          <button
            onClick={() => onRemove(item.ticker)}
            className="p-1.5 rounded-lg text-muted hover:text-bear border border-transparent hover:border-bear transition-fast"
          >
            <Trash2 size={13} />
          </button>
        </div>
      </div>

      {/* Score bars */}
      {stock && (
        <div className="grid grid-cols-2 gap-x-4 gap-y-1.5 mb-3">
          {[
            ['Composite', composite],
            ['Momentum', stock.momentum_score],
            ['Revisions', stock.revision_score],
            ['Insider', stock.insider_score],
          ].map(([label, val]) => (
            <div key={label} className="flex items-center gap-2">
              <span className="text-xs text-muted w-20">{label}</span>
              <div className="flex-1 h-1 rounded-full bg-border">
                <div
                  className="h-1 rounded-full"
                  style={{ width: `${val || 0}%`, background: scoreColor(val) }}
                />
              </div>
              <span className="text-xs font-mono w-6 text-right" style={{ color: scoreColor(val) }}>
                {val != null ? Math.round(val) : '—'}
              </span>
            </div>
          ))}
        </div>
      )}

      {/* Entry price */}
      {entryPrice && (
        <div className="flex items-center gap-3 text-xs mb-3">
          <span className="text-muted">Entry: <span className="font-mono text-white">${entryPrice.toFixed(2)}</span></span>
          {plPct != null && (
            <span className="flex items-center gap-1 font-mono" style={{ color: plPct >= 0 ? '#00e89d' : '#ff4d6a' }}>
              {plPct >= 0 ? <TrendingUp size={11} /> : <TrendingDown size={11} />}
              {pct(plPct)}
            </span>
          )}
        </div>
      )}

      {/* Notes */}
      {editing ? (
        <div onClick={e => e.stopPropagation()}>
          <textarea
            className="w-full text-xs rounded-lg px-3 py-2 border border-border bg-bg-primary text-white resize-none focus:outline-none focus:border-info"
            rows={2}
            value={notesDraft}
            onChange={e => setNotesDraft(e.target.value)}
            placeholder="Add notes..."
          />
          <div className="flex gap-2 mt-1.5">
            <button onClick={saveNotes} className="flex items-center gap-1 text-xs px-2 py-1 rounded text-bull hover:bg-bull hover:bg-opacity-10 transition-fast">
              <Check size={12} /> Save
            </button>
            <button onClick={() => setEditing(false)} className="flex items-center gap-1 text-xs px-2 py-1 rounded text-muted hover:text-white transition-fast">
              <X size={12} /> Cancel
            </button>
          </div>
        </div>
      ) : (
        item.notes && (
          <div className="text-xs text-muted italic border-t border-border pt-2 mt-1">{item.notes}</div>
        )
      )}

      {stock?.is_falling_knife && (
        <div className="mt-2 text-xs px-2 py-1 rounded" style={{ background: '#ff4d6a15', color: '#ff4d6a' }}>
          ⚠ Falling knife detected
        </div>
      )}
    </div>
  )
}

export default function Watchlist() {
  const { watchlist, loading, removeFromWatchlist, updateWatchlistItem } = useWatchlist()
  const { results } = useScreener({ limit: 500 })
  const navigate = useNavigate()

  if (loading) {
    return (
      <div className="flex items-center justify-center py-32 text-muted">
        <RefreshCw size={18} className="animate-spin mr-2" />
        Loading watchlist...
      </div>
    )
  }

  if (watchlist.length === 0) {
    return (
      <div className="max-w-2xl mx-auto p-6 text-center py-24">
        <Star size={40} className="text-muted mx-auto mb-4 opacity-40" />
        <h2 className="text-xl font-semibold mb-2">Your watchlist is empty</h2>
        <p className="text-muted text-sm mb-6">Click the star icon on any stock in the screener to add it here.</p>
        <button
          onClick={() => navigate('/')}
          className="px-5 py-2 rounded-xl border border-border text-sm hover:border-info hover:text-white transition-fast"
        >
          Go to screener
        </button>
      </div>
    )
  }

  return (
    <div className="max-w-5xl mx-auto p-6">
      <div className="flex items-center gap-2 mb-6">
        <Star size={20} style={{ color: '#ffd866' }} />
        <h1 className="text-lg font-semibold">Watchlist</h1>
        <span className="text-sm text-muted">({watchlist.length} stocks)</span>
      </div>

      <div className="grid grid-cols-2 xl:grid-cols-3 gap-4">
        {watchlist.map(item => (
          <WatchlistCard
            key={item.ticker}
            item={item}
            stockData={results?.stocks || []}
            onRemove={removeFromWatchlist}
            onUpdate={updateWatchlistItem}
          />
        ))}
      </div>
    </div>
  )
}
