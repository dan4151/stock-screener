import React from 'react'
import { SlidersHorizontal, RotateCcw } from 'lucide-react'

const SECTORS = [
  'Technology', 'Healthcare', 'Industrials', 'Consumer Discretionary',
  'Financials', 'Energy', 'Materials', 'Consumer Staples',
  'Real Estate', 'Communication Services', 'Utilities',
]

const PRESETS = {
  conservative: {
    label: 'Conservative',
    desc: 'High scores, large caps',
    filters: { minScore: 70, minMarketCap: 1e9, hideFallingKnives: true, revisionsUpOnly: true },
  },
  balanced: {
    label: 'Balanced',
    desc: 'Default balanced view',
    filters: { minScore: 55, minMarketCap: 3e8, hideFallingKnives: true },
  },
  aggressive: {
    label: 'Aggressive',
    desc: 'All signals, any cap',
    filters: { minScore: 40, minMarketCap: 3e8, hideFallingKnives: false },
  },
}

function Toggle({ label, checked, onChange }) {
  return (
    <label className="flex items-center justify-between cursor-pointer py-1.5 group">
      <span className="text-sm text-muted group-hover:text-white transition-fast">{label}</span>
      <button
        role="switch"
        aria-checked={checked}
        onClick={() => onChange(!checked)}
        className="w-9 h-5 rounded-full relative transition-all duration-200 flex-shrink-0"
        style={{ background: checked ? '#00e89d40' : '#323845', border: `1px solid ${checked ? '#00e89d' : '#4a5568'}` }}
      >
        <span
          className="absolute top-0.5 w-3.5 h-3.5 rounded-full transition-all duration-200"
          style={{
            left: checked ? 'calc(100% - 16px)' : '2px',
            background: checked ? '#00e89d' : '#8892a4',
          }}
        />
      </button>
    </label>
  )
}

function RangeSlider({ label, value, min, max, step, onChange, format }) {
  return (
    <div className="mb-4">
      <div className="flex justify-between items-center mb-2">
        <span className="text-xs text-muted">{label}</span>
        <span className="text-xs font-mono text-white">{format ? format(value) : value}</span>
      </div>
      <input
        type="range"
        min={min} max={max} step={step}
        value={value}
        onChange={e => onChange(Number(e.target.value))}
        className="w-full h-1 rounded-full appearance-none cursor-pointer"
        style={{
          background: `linear-gradient(to right, #4d8eff 0%, #4d8eff ${((value - min) / (max - min)) * 100}%, #323845 ${((value - min) / (max - min)) * 100}%, #323845 100%)`
        }}
      />
    </div>
  )
}

function formatMarketCap(v) {
  if (v >= 1e9) return `$${(v / 1e9).toFixed(1)}B`
  return `$${(v / 1e6).toFixed(0)}M`
}

export default function FilterPanel({ filters, onChange, onReset }) {
  const setFilter = (key, val) => onChange({ ...filters, [key]: val })
  const applyPreset = (preset) => onChange({ ...filters, ...PRESETS[preset].filters })

  return (
    <div className="w-64 flex-shrink-0">
      <div className="sticky top-20 rounded-xl border border-border bg-bg-card p-4 space-y-5">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <SlidersHorizontal size={15} className="text-info" />
            <span className="text-sm font-semibold">Filters</span>
          </div>
          <button onClick={onReset} className="text-xs text-muted hover:text-white flex items-center gap-1 transition-fast">
            <RotateCcw size={11} />
            Reset
          </button>
        </div>

        {/* Presets */}
        <div>
          <div className="text-xs text-muted mb-2 uppercase tracking-wider">Quick presets</div>
          <div className="flex flex-col gap-1.5">
            {Object.entries(PRESETS).map(([key, preset]) => (
              <button
                key={key}
                onClick={() => applyPreset(key)}
                className="text-left px-3 py-2 rounded-lg text-sm transition-fast border"
                style={{ background: '#272b34', borderColor: '#323845' }}
                onMouseEnter={e => e.currentTarget.style.borderColor = '#4d8eff'}
                onMouseLeave={e => e.currentTarget.style.borderColor = '#323845'}
              >
                <div className="font-medium text-white text-xs">{preset.label}</div>
                <div className="text-muted text-xs">{preset.desc}</div>
              </button>
            ))}
          </div>
        </div>

        <div className="border-t border-border" />

        {/* Score slider */}
        <RangeSlider
          label="Min composite score"
          value={filters.minScore ?? 0}
          min={0} max={100} step={5}
          onChange={v => setFilter('minScore', v)}
          format={v => v}
        />

        {/* Market cap */}
        <div>
          <div className="text-xs text-muted mb-2">Min market cap</div>
          <RangeSlider
            label=""
            value={filters.minMarketCap ?? 3e8}
            min={3e8} max={5e9} step={1e8}
            onChange={v => setFilter('minMarketCap', v)}
            format={formatMarketCap}
          />
          <div className="text-xs text-muted mt-1 mb-2">Max market cap</div>
          <RangeSlider
            label=""
            value={filters.maxMarketCap ?? 1e10}
            min={5e8} max={1e10} step={5e8}
            onChange={v => setFilter('maxMarketCap', v)}
            format={formatMarketCap}
          />
        </div>

        <div className="border-t border-border" />

        {/* Toggles */}
        <div>
          <div className="text-xs text-muted mb-1 uppercase tracking-wider">Signal filters</div>
          <Toggle
            label="Hide falling knives"
            checked={filters.hideFallingKnives ?? false}
            onChange={v => setFilter('hideFallingKnives', v)}
          />
          <Toggle
            label="Insider buying only"
            checked={filters.insiderBuyingOnly ?? false}
            onChange={v => setFilter('insiderBuyingOnly', v)}
          />
          <Toggle
            label="Revisions up only"
            checked={filters.revisionsUpOnly ?? false}
            onChange={v => setFilter('revisionsUpOnly', v)}
          />
        </div>

        <div className="border-t border-border" />

        {/* Sector filter */}
        <div>
          <div className="text-xs text-muted mb-2 uppercase tracking-wider">Sector</div>
          <select
            value={filters.sector || ''}
            onChange={e => setFilter('sector', e.target.value || null)}
            className="w-full text-sm rounded-lg px-3 py-2 border border-border bg-bg-primary text-white focus:outline-none focus:border-info"
          >
            <option value="">All sectors</option>
            {SECTORS.map(s => <option key={s} value={s}>{s}</option>)}
          </select>
        </div>
      </div>
    </div>
  )
}
