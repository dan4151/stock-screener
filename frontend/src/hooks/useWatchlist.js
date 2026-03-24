import { useState, useEffect, useCallback } from 'react'

const API = '/api'

export function useWatchlist() {
  const [watchlist, setWatchlist] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  const fetchWatchlist = useCallback(() => {
    setLoading(true)
    fetch(`${API}/watchlist`)
      .then(r => r.json())
      .then(d => { setWatchlist(d); setLoading(false) })
      .catch(e => { setError(e.message); setLoading(false) })
  }, [])

  useEffect(() => { fetchWatchlist() }, [fetchWatchlist])

  const addToWatchlist = useCallback(async (ticker, notes = null, entryPrice = null) => {
    const res = await fetch(`${API}/watchlist`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ ticker, notes, entry_price: entryPrice }),
    })
    if (!res.ok) {
      const err = await res.json()
      throw new Error(err.detail || 'Failed to add')
    }
    const item = await res.json()
    setWatchlist(prev => [...prev, item])
    return item
  }, [])

  const removeFromWatchlist = useCallback(async (ticker) => {
    await fetch(`${API}/watchlist/${ticker}`, { method: 'DELETE' })
    setWatchlist(prev => prev.filter(w => w.ticker !== ticker))
  }, [])

  const updateWatchlistItem = useCallback(async (ticker, updates) => {
    const res = await fetch(`${API}/watchlist/${ticker}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(updates),
    })
    const updated = await res.json()
    setWatchlist(prev => prev.map(w => w.ticker === ticker ? updated : w))
    return updated
  }, [])

  const isInWatchlist = useCallback((ticker) => {
    return watchlist.some(w => w.ticker === ticker)
  }, [watchlist])

  return {
    watchlist,
    loading,
    error,
    addToWatchlist,
    removeFromWatchlist,
    updateWatchlistItem,
    isInWatchlist,
    refetch: fetchWatchlist,
  }
}
