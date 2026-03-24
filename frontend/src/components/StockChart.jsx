import React, { useMemo } from 'react'
import {
  ComposedChart, Line, Bar, XAxis, YAxis, Tooltip,
  ResponsiveContainer, CartesianGrid, ReferenceLine,
} from 'recharts'

function formatDate(dateStr) {
  const d = new Date(dateStr)
  return d.toLocaleDateString('en-US', { month: 'short', day: 'numeric' })
}

function formatDateFull(dateStr) {
  const d = new Date(dateStr)
  return d.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' })
}

const CustomTooltip = ({ active, payload, label }) => {
  if (!active || !payload || !payload.length) return null
  const data = payload[0]?.payload

  return (
    <div className="rounded-lg p-3 border text-xs" style={{ background: '#21252d', borderColor: '#323845' }}>
      <div className="text-muted mb-1">{formatDateFull(label)}</div>
      {data?.close && (
        <div className="font-mono text-white font-semibold">${data.close.toFixed(2)}</div>
      )}
      {data?.ma50 && (
        <div style={{ color: '#4d8eff' }}>MA50: ${data.ma50.toFixed(2)}</div>
      )}
      {data?.ma200 && (
        <div style={{ color: '#ffd866' }}>MA200: ${data.ma200.toFixed(2)}</div>
      )}
      {data?.volume && (
        <div className="text-muted mt-0.5">Vol: {(data.volume / 1e6).toFixed(1)}M</div>
      )}
    </div>
  )
}

export default function StockChart({ priceHistory, ma50, ma200 }) {
  const data = useMemo(() => {
    if (!priceHistory || priceHistory.length === 0) return []

    // Compute rolling MAs
    const closes = priceHistory.map(p => p.close)
    return priceHistory.map((p, i) => {
      const ma50_val = i >= 49 ? closes.slice(i - 49, i + 1).reduce((a, b) => a + b, 0) / 50 : null
      const ma200_val = i >= 199 ? closes.slice(i - 199, i + 1).reduce((a, b) => a + b, 0) / 200 : null
      return {
        date: p.date,
        close: p.close,
        open: p.open,
        high: p.high,
        low: p.low,
        volume: p.volume,
        ma50: ma50_val,
        ma200: ma200_val,
      }
    })
  }, [priceHistory])

  if (!data.length) {
    return (
      <div className="h-64 flex items-center justify-center text-muted text-sm rounded-xl border border-border">
        No price data available
      </div>
    )
  }

  const prices = data.map(d => d.close).filter(Boolean)
  const minPrice = Math.min(...prices) * 0.98
  const maxPrice = Math.max(...prices) * 1.02
  const maxVol = Math.max(...data.map(d => d.volume || 0))

  // Show every ~30th label to avoid clutter
  const tickInterval = Math.floor(data.length / 8)

  return (
    <div className="rounded-xl border border-border p-4 bg-bg-card">
      <div className="flex items-center gap-4 mb-4 text-xs">
        <div className="flex items-center gap-1.5"><span className="w-4 h-0.5 inline-block rounded" style={{ background: '#e2e8f0' }} />Price</div>
        <div className="flex items-center gap-1.5"><span className="w-4 h-0.5 inline-block rounded" style={{ background: '#4d8eff' }} />50-day MA</div>
        <div className="flex items-center gap-1.5"><span className="w-4 h-0.5 inline-block rounded" style={{ background: '#ffd866' }} />200-day MA</div>
        <div className="flex items-center gap-1.5"><span className="w-4 h-2 inline-block rounded" style={{ background: '#4d8eff30' }} />Volume</div>
      </div>
      <ResponsiveContainer width="100%" height={300}>
        <ComposedChart data={data} margin={{ top: 5, right: 10, left: 0, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#323845" vertical={false} />
          <XAxis
            dataKey="date"
            tick={{ fontSize: 10, fill: '#8892a4' }}
            tickFormatter={formatDate}
            interval={tickInterval}
            axisLine={false}
            tickLine={false}
          />
          <YAxis
            yAxisId="price"
            domain={[minPrice, maxPrice]}
            tick={{ fontSize: 10, fill: '#8892a4' }}
            tickFormatter={v => `$${v.toFixed(0)}`}
            axisLine={false}
            tickLine={false}
            width={52}
          />
          <YAxis
            yAxisId="volume"
            orientation="right"
            domain={[0, maxVol * 4]}
            hide
          />
          <Tooltip content={<CustomTooltip />} />
          <Bar yAxisId="volume" dataKey="volume" fill="#4d8eff" opacity={0.2} isAnimationActive={false} />
          <Line yAxisId="price" type="monotone" dataKey="close" stroke="#e2e8f0" strokeWidth={1.5} dot={false} isAnimationActive={false} />
          <Line yAxisId="price" type="monotone" dataKey="ma50" stroke="#4d8eff" strokeWidth={1.5} dot={false} isAnimationActive={false} strokeDasharray="4 2" />
          <Line yAxisId="price" type="monotone" dataKey="ma200" stroke="#ffd866" strokeWidth={1.5} dot={false} isAnimationActive={false} strokeDasharray="4 2" />
        </ComposedChart>
      </ResponsiveContainer>
    </div>
  )
}
