import React, { useState } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { ArrowLeft, Star, StarOff, TrendingUp, TrendingDown, AlertTriangle, RefreshCw } from 'lucide-react'
import ScoreCard from '../components/ScoreCard.jsx'
import StockChart from '../components/StockChart.jsx'
import RiskFlags from '../components/RiskFlags.jsx'
import { SignalList } from '../components/SignalBadges.jsx'
import { useStockDetail } from '../hooks/useScreener.js'
import { useWatchlist } from '../hooks/useWatchlist.js'

function formatCap(cap) {
  if (!cap) return '—'
  if (cap >= 1e9) return `$${(cap / 1e9).toFixed(2)}B`
  return `$${(cap / 1e6).toFixed(0)}M`
}

function pct(v) {
  if (v == null) return '—'
  const sign = v >= 0 ? '+' : ''
  return `${sign}${(v * 100).toFixed(1)}%`
}

function RangeBar({ value, low, high }) {
  if (!value || !low || !high) return null
  const pos = Math.max(0, Math.min(100, ((value - low) / (high - low)) * 100))
  return (
    <div className="relative h-2 rounded-full mt-1" style={{ background: '#323845' }}>
      <div className="absolute inset-y-0 left-0 rounded-full" style={{ width: `${pos}%`, background: '#4d8eff' }} />
      <div className="absolute top-1/2 -translate-y-1/2 w-3 h-3 rounded-full border-2 border-white"
        style={{ left: `calc(${pos}% - 6px)`, background: '#4d8eff' }} />
    </div>
  )
}

function InsiderTable({ trades }) {
  if (!trades || trades.length === 0) {
    return <div className="text-sm text-muted py-4">No recent insider transactions.</div>
  }
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm border-collapse">
        <thead>
          <tr className="border-b border-border">
            {['Date', 'Insider', 'Title', 'Type', 'Shares', 'Price', 'Value'].map(h => (
              <th key={h} className="text-left px-3 py-2 text-xs text-muted uppercase tracking-wider">{h}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {trades.map(t => (
            <tr key={t.id} className="border-b border-border">
              <td className="px-3 py-2 font-mono text-xs text-muted">{t.date}</td>
              <td className="px-3 py-2 text-xs">{t.insider_name || '—'}</td>
              <td className="px-3 py-2 text-xs text-muted">{t.title || '—'}</td>
              <td className="px-3 py-2">
                <span className="text-xs font-medium px-2 py-0.5 rounded"
                  style={{
                    background: t.trade_type === 'Buy' ? '#00e89d20' : '#ff4d6a20',
                    color: t.trade_type === 'Buy' ? '#00e89d' : '#ff4d6a',
                  }}>
                  {t.trade_type}
                </span>
              </td>
              <td className="px-3 py-2 font-mono text-xs">{t.shares?.toLocaleString() || '—'}</td>
              <td className="px-3 py-2 font-mono text-xs">{t.price ? `$${t.price.toFixed(2)}` : '—'}</td>
              <td className="px-3 py-2 font-mono text-xs">{t.total_value ? `$${(t.total_value / 1000).toFixed(0)}K` : '—'}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

function EarningsTable({ estimates }) {
  if (!estimates || estimates.length === 0) {
    return <div className="text-sm text-muted py-4">No earnings estimate data available.</div>
  }
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm">
        <thead>
          <tr className="border-b border-border">
            {['Period', 'Consensus EPS', '30d Ago', '60d Ago', 'Revisions Up', 'Revisions Down', 'Trend'].map(h => (
              <th key={h} className="text-left px-3 py-2 text-xs text-muted uppercase tracking-wider">{h}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {estimates.map((e, i) => {
            const change = e.consensus_eps && e.eps_estimate_30d_ago
              ? ((e.consensus_eps - e.eps_estimate_30d_ago) / Math.abs(e.eps_estimate_30d_ago)) * 100
              : null
            return (
              <tr key={i} className="border-b border-border">
                <td className="px-3 py-2 text-xs capitalize">{e.period.replace(/_/g, ' ')}</td>
                <td className="px-3 py-2 font-mono text-xs">{e.consensus_eps != null ? `$${e.consensus_eps.toFixed(2)}` : '—'}</td>
                <td className="px-3 py-2 font-mono text-xs text-muted">{e.eps_estimate_30d_ago != null ? `$${e.eps_estimate_30d_ago.toFixed(2)}` : '—'}</td>
                <td className="px-3 py-2 font-mono text-xs text-muted">{e.eps_estimate_60d_ago != null ? `$${e.eps_estimate_60d_ago.toFixed(2)}` : '—'}</td>
                <td className="px-3 py-2 font-mono text-xs" style={{ color: '#00e89d' }}>{e.num_revisions_up ?? '—'}</td>
                <td className="px-3 py-2 font-mono text-xs" style={{ color: '#ff4d6a' }}>{e.num_revisions_down ?? '—'}</td>
                <td className="px-3 py-2">
                  {change != null && (
                    <span className="flex items-center gap-1 text-xs font-mono"
                      style={{ color: change >= 0 ? '#00e89d' : '#ff4d6a' }}>
                      {change >= 0 ? <TrendingUp size={12} /> : <TrendingDown size={12} />}
                      {change >= 0 ? '+' : ''}{change.toFixed(1)}%
                    </span>
                  )}
                </td>
              </tr>
            )
          })}
        </tbody>
      </table>
    </div>
  )
}

function BullBearSection({ bullCase, bearCase }) {
  return (
    <div className="grid grid-cols-2 gap-4">
      <div className="rounded-xl border p-4" style={{ borderColor: '#00e89d30', background: '#00e89d08' }}>
        <div className="flex items-center gap-2 mb-3">
          <TrendingUp size={15} style={{ color: '#00e89d' }} />
          <span className="text-sm font-semibold" style={{ color: '#00e89d' }}>Why it might go up</span>
        </div>
        {bullCase.length === 0 ? (
          <p className="text-xs text-muted">No strong bullish signals identified.</p>
        ) : (
          <ul className="space-y-2">
            {bullCase.map((item, i) => (
              <li key={i} className="text-xs text-muted leading-relaxed flex gap-2">
                <span className="mt-0.5 flex-shrink-0" style={{ color: '#00e89d' }}>•</span>
                {item}
              </li>
            ))}
          </ul>
        )}
      </div>
      <div className="rounded-xl border p-4" style={{ borderColor: '#ff4d6a30', background: '#ff4d6a08' }}>
        <div className="flex items-center gap-2 mb-3">
          <TrendingDown size={15} style={{ color: '#ff4d6a' }} />
          <span className="text-sm font-semibold" style={{ color: '#ff4d6a' }}>Why it might not</span>
        </div>
        {bearCase.length === 0 ? (
          <p className="text-xs text-muted">No significant bearish signals.</p>
        ) : (
          <ul className="space-y-2">
            {bearCase.map((item, i) => (
              <li key={i} className="text-xs text-muted leading-relaxed flex gap-2">
                <span className="mt-0.5 flex-shrink-0" style={{ color: '#ff4d6a' }}>•</span>
                {item}
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  )
}

export default function StockDetail() {
  const { ticker } = useParams()
  const navigate = useNavigate()
  const { data: stock, loading, error } = useStockDetail(ticker)
  const { isInWatchlist, addToWatchlist, removeFromWatchlist } = useWatchlist()

  const inWL = isInWatchlist(ticker)

  const handleWLToggle = async () => {
    try {
      if (inWL) {
        await removeFromWatchlist(ticker)
      } else {
        await addToWatchlist(ticker)
      }
    } catch (e) {
      // Ignore
    }
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center py-32 text-muted">
        <RefreshCw size={20} className="animate-spin mr-3" />
        Loading {ticker}...
      </div>
    )
  }

  if (error || !stock) {
    return (
      <div className="p-6">
        <button onClick={() => navigate('/')} className="flex items-center gap-2 text-muted hover:text-white mb-4 text-sm transition-fast">
          <ArrowLeft size={16} /> Back to screener
        </button>
        <div className="text-bear">Error: {error || 'Stock not found'}</div>
      </div>
    )
  }

  const change1m = stock.ret_1m
  const changeColor = change1m >= 0 ? '#00e89d' : '#ff4d6a'

  return (
    <div className="max-w-6xl mx-auto p-6 space-y-6">
      {/* Header */}
      <div>
        <button onClick={() => navigate('/')} className="flex items-center gap-2 text-muted hover:text-white mb-4 text-sm transition-fast">
          <ArrowLeft size={16} /> Back to screener
        </button>
        <div className="flex items-start justify-between">
          <div>
            <div className="flex items-center gap-3 mb-1">
              <h1 className="text-3xl font-bold font-mono">{stock.ticker}</h1>
              {stock.is_falling_knife && (
                <span className="flex items-center gap-1 text-xs px-2 py-1 rounded-full font-medium"
                  style={{ background: '#ff4d6a22', color: '#ff4d6a', border: '1px solid #ff4d6a40' }}>
                  <AlertTriangle size={11} /> Falling knife
                </span>
              )}
            </div>
            <div className="text-muted text-sm">{stock.name}</div>
            <div className="flex items-center gap-3 mt-1 text-xs text-muted">
              <span>{stock.sector}</span>
              {stock.industry && <><span>·</span><span>{stock.industry}</span></>}
              <span>·</span>
              <span>{formatCap(stock.market_cap)} market cap</span>
            </div>
          </div>
          <div className="flex items-center gap-3">
            <div className="text-right">
              <div className="text-2xl font-bold font-mono">
                {stock.current_price ? `$${stock.current_price.toFixed(2)}` : '—'}
              </div>
              {change1m != null && (
                <div className="text-sm font-mono" style={{ color: changeColor }}>
                  {pct(change1m)} (1 month)
                </div>
              )}
            </div>
            <button
              onClick={handleWLToggle}
              className="p-2.5 rounded-xl border border-border hover:border-warn transition-fast"
              style={{ color: inWL ? '#ffd866' : '#8892a4' }}
            >
              {inWL ? <Star size={18} fill="#ffd866" /> : <StarOff size={18} />}
            </button>
          </div>
        </div>

        {/* 52-week range */}
        {stock.high_52w && stock.low_52w && stock.current_price && (
          <div className="mt-4 max-w-sm">
            <div className="flex justify-between text-xs text-muted mb-1">
              <span>52W Low: ${stock.low_52w.toFixed(2)}</span>
              <span>52W High: ${stock.high_52w.toFixed(2)}</span>
            </div>
            <RangeBar value={stock.current_price} low={stock.low_52w} high={stock.high_52w} />
          </div>
        )}
      </div>

      {/* Main grid */}
      <div className="grid grid-cols-3 gap-6">
        <div className="col-span-1">
          <ScoreCard stock={stock} showDetail />
        </div>
        <div className="col-span-2 space-y-4">
          {/* Quick stats */}
          <div className="grid grid-cols-3 gap-3">
            {[
              { label: 'RSI', value: stock.rsi ? stock.rsi.toFixed(0) : '—' },
              { label: '50-day MA', value: stock.ma50 ? `$${stock.ma50.toFixed(2)}` : '—' },
              { label: '200-day MA', value: stock.ma200 ? `$${stock.ma200.toFixed(2)}` : '—' },
              { label: '% from High', value: stock.pct_from_high != null ? pct(stock.pct_from_high) : '—' },
              { label: '1-month Return', value: stock.ret_1m != null ? pct(stock.ret_1m) : '—' },
              { label: 'Market Cap', value: formatCap(stock.market_cap) },
            ].map(({ label, value }) => (
              <div key={label} className="bg-bg-card border border-border rounded-xl px-4 py-3">
                <div className="text-xs text-muted mb-1">{label}</div>
                <div className="font-mono text-sm font-semibold">{value}</div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Bull/Bear */}
      <div>
        <h2 className="text-base font-semibold mb-3">Investment Case</h2>
        <BullBearSection bullCase={stock.bull_case || []} bearCase={stock.bear_case || []} />
      </div>

      {/* Price chart */}
      <div>
        <h2 className="text-base font-semibold mb-3">Price Chart (1 Year)</h2>
        <StockChart priceHistory={stock.price_history} ma50={stock.ma50} ma200={stock.ma200} />
      </div>

      {/* Signals and risk in columns */}
      <div className="grid grid-cols-2 gap-6">
        <div>
          <h2 className="text-base font-semibold mb-3">Active Signals ({stock.signals?.length || 0})</h2>
          <SignalList signals={stock.signals || []} />
        </div>
        <div>
          <h2 className="text-base font-semibold mb-3">Risk Flags</h2>
          <RiskFlags flags={stock.risk_flags || []} />
        </div>
      </div>

      {/* Earnings estimates */}
      <div>
        <h2 className="text-base font-semibold mb-3">Earnings Estimates & Revisions</h2>
        <div className="bg-bg-card border border-border rounded-xl overflow-hidden">
          <EarningsTable estimates={stock.earnings_estimates || []} />
        </div>
      </div>

      {/* Insider trades */}
      <div>
        <h2 className="text-base font-semibold mb-3">Insider Transactions (Last 6 Months)</h2>
        <div className="bg-bg-card border border-border rounded-xl overflow-hidden">
          <InsiderTable trades={stock.insider_trades || []} />
        </div>
      </div>
    </div>
  )
}
