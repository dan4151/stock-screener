import { BrowserRouter, Routes, Route, NavLink } from 'react-router-dom'
import { BarChart2, Star, Activity, RefreshCw, Circle } from 'lucide-react'
import Dashboard from './pages/Dashboard.jsx'
import StockDetail from './pages/StockDetail.jsx'
import Watchlist from './pages/Watchlist.jsx'
import { useStatus } from './hooks/useScreener.js'

function StatusDot({ freshness }) {
  const color = { fresh: '#00e89d', stale: '#ffd866', very_stale: '#ff4d6a', no_data: '#8892a4' }
  return (
    <span
      className="inline-block w-2 h-2 rounded-full"
      style={{ background: color[freshness] || '#8892a4' }}
    />
  )
}

function NavBar() {
  const { status } = useStatus()

  return (
    <nav className="fixed top-0 left-0 right-0 z-50 h-14 flex items-center px-6 gap-6"
      style={{ background: '#21252d', borderBottom: '1px solid #323845' }}>
      <div className="flex items-center gap-2 mr-6">
        <BarChart2 size={20} className="text-info" />
        <span className="font-semibold text-white tracking-tight">StockScreener</span>
      </div>

      <NavLink
        to="/"
        end
        className={({ isActive }) =>
          `flex items-center gap-1.5 text-sm px-3 py-1.5 rounded-md transition-fast ${
            isActive ? 'bg-bg-card text-white' : 'text-muted hover:text-white'
          }`
        }
      >
        <Activity size={15} />
        Screener
      </NavLink>

      <NavLink
        to="/watchlist"
        className={({ isActive }) =>
          `flex items-center gap-1.5 text-sm px-3 py-1.5 rounded-md transition-fast ${
            isActive ? 'bg-bg-card text-white' : 'text-muted hover:text-white'
          }`
        }
      >
        <Star size={15} />
        Watchlist
      </NavLink>

      <div className="ml-auto flex items-center gap-4 text-xs text-muted font-mono">
        {status && (
          <>
            <span className="flex items-center gap-1.5">
              <StatusDot freshness={status.data_freshness} />
              {status.data_freshness === 'fresh' ? 'Data fresh' :
               status.data_freshness === 'stale' ? 'Data stale' :
               status.data_freshness === 'very_stale' ? 'Data old' : 'No data'}
            </span>
            <span>{status.stocks_with_scores} scored</span>
            {status.is_market_open && (
              <span className="text-bull flex items-center gap-1">
                <Circle size={8} fill="#00e89d" />
                Market open
              </span>
            )}
          </>
        )}
      </div>
    </nav>
  )
}

export default function App() {
  return (
    <BrowserRouter>
      <NavBar />
      <div className="pt-14">
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/stock/:ticker" element={<StockDetail />} />
          <Route path="/watchlist" element={<Watchlist />} />
        </Routes>
      </div>
    </BrowserRouter>
  )
}
