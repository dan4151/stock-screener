import { useState, useEffect, useCallback } from 'react'

const API = '/api'

function useFetch(url, deps = []) {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  useEffect(() => {
    if (!url) return
    let cancelled = false
    setLoading(true)
    setError(null)
    fetch(url)
      .then(r => {
        if (!r.ok) throw new Error(`HTTP ${r.status}`)
        return r.json()
      })
      .then(d => { if (!cancelled) { setData(d); setLoading(false) } })
      .catch(e => { if (!cancelled) { setError(e.message); setLoading(false) } })
    return () => { cancelled = true }
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps)

  return { data, loading, error }
}

export function useScreener(filters = {}) {
  const [results, setResults] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  const fetchScreener = useCallback(() => {
    setLoading(true)
    setError(null)
    const params = new URLSearchParams()
    if (filters.minScore != null) params.set('min_score', filters.minScore)
    if (filters.minMarketCap) params.set('min_market_cap', filters.minMarketCap)
    if (filters.maxMarketCap) params.set('max_market_cap', filters.maxMarketCap)
    if (filters.sector) params.set('sector', filters.sector)
    if (filters.excludeSectors) params.set('exclude_sectors', filters.excludeSectors)
    if (filters.sortBy) params.set('sort_by', filters.sortBy)
    if (filters.order) params.set('order', filters.order)
    if (filters.limit) params.set('limit', filters.limit)
    if (filters.hideFallingKnives) params.set('hide_falling_knives', 'true')
    if (filters.insiderBuyingOnly) params.set('insider_buying_only', 'true')
    if (filters.revisionsUpOnly) params.set('revisions_up_only', 'true')

    fetch(`${API}/screener?${params}`)
      .then(r => { if (!r.ok) throw new Error(`HTTP ${r.status}`); return r.json() })
      .then(d => { setResults(d); setLoading(false) })
      .catch(e => { setError(e.message); setLoading(false) })
  }, [JSON.stringify(filters)])

  useEffect(() => { fetchScreener() }, [fetchScreener])

  return { results, loading, error, refetch: fetchScreener }
}

export function useStockDetail(ticker) {
  return useFetch(ticker ? `${API}/stock/${ticker}` : null, [ticker])
}

export function useSectors() {
  return useFetch(`${API}/sectors`, [])
}

export function useStatus() {
  const { data: status, loading, error } = useFetch(`${API}/status`, [])
  return { status, loading, error }
}

export function useRefresh() {
  const [refreshing, setRefreshing] = useState(false)
  const [message, setMessage] = useState(null)

  const triggerRefresh = useCallback(() => {
    setRefreshing(true)
    fetch(`${API}/refresh`, { method: 'POST' })
      .then(r => r.json())
      .then(d => { setMessage(d.message); setRefreshing(false) })
      .catch(() => { setMessage('Refresh failed'); setRefreshing(false) })
  }, [])

  return { triggerRefresh, refreshing, message }
}
