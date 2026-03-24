import React, { useState, useCallback } from 'react'
import { RefreshCw, TrendingUp, Activity, BarChart2 } from 'lucide-react'
import FilterPanel from '../components/FilterPanel.jsx'
import ScreenerTable from '../components/ScreenerTable.jsx'
import { useScreener, useRefresh } from '../hooks/useScreener.js'
import { useWatchlist } from '../hooks/useWatchlist.js'

const DEFAULT_FILTERS = {
  minScore: 0,
  minMarketCap: 300_000_000,
  maxMarketCap: 10_000_000_000,
  sector: null,
  hideFallingKnives: false,
  insiderBuyingOnly: false,
  revisionsUpOnly: false,
  sortBy: 'composite_score',
  order: 'desc',
  limit: 200,
}

function StatCard({ icon: Icon, label, value, color }) {
  return (
    <div className="bg-bg-card border border-border rounded-xl px-5 py-4 flex items-center gap-3">
      <div className="p-2 rounded-lg" style={{ background: `${color}20` }}>
        <Icon size={18} style={{ color }} />
      </div>
      <div>
        <div className="text-xl font-bold font-mono text-white">{value ?? '—'}</div>
        <div className="text-xs text-muted">{label}</div>
      </div>
    </div>
  )
}

export default function Dashboard() {
  const [filters, setFilters] = useState(DEFAULT_FILTERS)
  const { results, loading, error, refetch } = useScreener(filters)
  const { watchlist, addToWatchlist, removeFromWatchlist } = useWatchlist()
  const { triggerRefresh, refreshing, message } = useRefresh()

  const handleWatchlistToggle = useCallback(async (ticker, isInWL) => {
    try {
      if (isInWL) {
        await removeFromWatchlist(ticker)
      } else {
        await addToWatchlist(ticker)
      }
    } catch (e) {
      // Already in watchlist or other error — silently ignore
    }
  }, [addToWatchlist, removeFromWatchlist])

  const handleRefresh = () => {
    triggerRefresh()
    setTimeout(refetch, 2000)
  }

  const stocks = results?.stocks || []
  const avgScore = results?.average_score
  const lastRefreshed = results?.last_refreshed
    ? new Date(results.last_refreshed).toLocaleDateString('en-US', { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' })
    : null

  return (
    <div className="flex h-[calc(100vh-56px)]">
      {/* Sidebar */}
      <div className="w-72 flex-shrink-0 overflow-y-auto p-4 border-r border-border">
        <FilterPanel
          filters={filters}
          onChange={setFilters}
          onReset={() => setFilters(DEFAULT_FILTERS)}
        />
      </div>

      {/* Main content */}
      <div className="flex-1 overflow-y-auto p-6">
        {/* Top stats */}
        <div className="flex items-center justify-between mb-5">
          <div className="flex items-center gap-3">
            <h1 className="text-lg font-semibold">Stock Screener</h1>
            {lastRefreshed && (
              <span className="text-xs text-muted">Updated {lastRefreshed}</span>
            )}
          </div>
          <button
            onClick={handleRefresh}
            disabled={refreshing}
            className="flex items-center gap-2 px-3 py-1.5 rounded-lg text-sm border border-border text-muted hover:text-white hover:border-info transition-fast disabled:opacity-50"
          >
            <RefreshCw size={13} className={refreshing ? 'animate-spin' : ''} />
            {refreshing ? 'Refreshing...' : 'Refresh data'}
          </button>
        </div>

        {message && (
          <div className="mb-4 px-4 py-2 rounded-lg text-sm border"
            style={{ background: '#4d8eff15', borderColor: '#4d8eff40', color: '#4d8eff' }}>
            {message}
          </div>
        )}

        <div className="grid grid-cols-3 gap-4 mb-6">
          <StatCard icon={BarChart2} label="Stocks screened" value={results?.total} color="#4d8eff" />
          <StatCard icon={TrendingUp} label="Avg composite score" value={avgScore ? `${avgScore}/100` : null} color="#00e89d" />
          <StatCard icon={Activity} label="High-score stocks (≥70)" value={stocks.filter(s => s.composite_score >= 70).length} color="#ffd866" />
        </div>

        {error && (
          <div className="mb-4 px-4 py-3 rounded-lg border text-sm"
            style={{ background: '#ff4d6a15', borderColor: '#ff4d6a40', color: '#ff4d6a' }}>
            {error === 'HTTP 422' || error.includes('422')
              ? 'API error — make sure the backend is running: uvicorn backend.main:app --reload --port 8000'
              : `Error loading data: ${error}`}
          </div>
        )}

        {loading ? (
          <div className="flex items-center justify-center py-24 text-muted">
            <RefreshCw size={20} className="animate-spin mr-3" />
            Loading screener data...
          </div>
        ) : (
          <ScreenerTable
            stocks={stocks}
            watchlist={watchlist}
            onWatchlistToggle={handleWatchlistToggle}
          />
        )}

        {!loading && stocks.length === 0 && !error && (
          <div className="mt-8 text-center text-muted">
            <p className="text-base mb-2">No stocks found.</p>
            <p className="text-sm">Run <code className="font-mono text-xs bg-bg-card px-1 py-0.5 rounded">python -m scripts.seed_universe</code> to populate the database.</p>
          </div>
        )}
      </div>
    </div>
  )
}
