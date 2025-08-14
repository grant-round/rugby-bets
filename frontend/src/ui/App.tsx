import React, { useEffect, useMemo, useState } from 'react'

interface FixtureOut {
  id: number
  tournament_id: number
  kickoff_utc: string
  home_team: string
  away_team: string
  venue?: string | null
  status: string
}

interface OddsOut {
  bookmaker: string
  market: string
  selection: 'home' | 'draw' | 'away'
  price: number
  prob: number
}

interface FairOut {
  p_home: number
  p_draw: number
  p_away: number
}

interface FixtureValueSnapshot {
  fixture: FixtureOut
  fair: FairOut
  best_prices: Record<string, OddsOut>
  value_pct: Record<string, number>
  bet_flags: Record<string, boolean>
}

const API_BASE = import.meta.env.VITE_API_BASE || 'http://localhost:8000'

export default function App() {
  const [data, setData] = useState<FixtureValueSnapshot[]>([])
  const [loading, setLoading] = useState(true)
  const [minValue, setMinValue] = useState(0)

  useEffect(() => {
    setLoading(true)
    fetch(`${API_BASE}/fixtures?days=14`)
      .then(res => res.json())
      .then(setData)
      .finally(() => setLoading(false))
  }, [])

  const filtered = useMemo(() => {
    return data.filter(row => {
      const best = Math.max(
        row.value_pct.home ?? -Infinity,
        row.value_pct.draw ?? -Infinity,
        row.value_pct.away ?? -Infinity,
      )
      return best >= minValue
    })
  }, [data, minValue])

  if (loading) return <div className="p-6">Loading…</div>

  return (
    <div className="p-6 max-w-6xl mx-auto">
      <h1 className="text-2xl font-semibold mb-4">Rugby Value Finder</h1>
      <div className="flex gap-4 items-center mb-4">
        <label className="text-sm">Min Value %</label>
        <input
          type="number"
          className="border px-2 py-1 rounded"
          value={minValue}
          onChange={e => setMinValue(parseFloat(e.target.value) || 0)}
        />
      </div>
      <div className="overflow-auto border rounded">
        <table className="min-w-full text-sm">
          <thead className="bg-gray-50">
            <tr>
              <th className="text-left p-2">Date/Time (UTC)</th>
              <th className="text-left p-2">Match</th>
              <th className="text-left p-2">Best Price H/D/A</th>
              <th className="text-left p-2">Fair H/D/A</th>
              <th className="text-left p-2">Value% H/D/A</th>
              <th className="text-left p-2">Books</th>
              <th className="text-left p-2">Bet?</th>
            </tr>
          </thead>
          <tbody>
            {filtered.map((row) => {
              const dt = new Date(row.fixture.kickoff_utc)
              const fairH = (row.fair.p_home > 0 ? (1/row.fair.p_home) : 0).toFixed(2)
              const fairD = (row.fair.p_draw > 0 ? (1/row.fair.p_draw) : 0).toFixed(2)
              const fairA = (row.fair.p_away > 0 ? (1/row.fair.p_away) : 0).toFixed(2)
              const bpH = row.best_prices.home?.price?.toFixed(2) ?? '-'
              const bpD = row.best_prices.draw?.price?.toFixed(2) ?? '-'
              const bpA = row.best_prices.away?.price?.toFixed(2) ?? '-'
              const vH = row.value_pct.home?.toFixed(1) ?? '-'
              const vD = row.value_pct.draw?.toFixed(1) ?? '-'
              const vA = row.value_pct.away?.toFixed(1) ?? '-'
              const bet = Object.values(row.bet_flags).some(Boolean)
              const books = [row.best_prices.home?.bookmaker, row.best_prices.draw?.bookmaker, row.best_prices.away?.bookmaker].filter(Boolean).join(', ')
              return (
                <tr key={row.fixture.id} className={bet ? 'bg-green-50' : ''}>
                  <td className="p-2 whitespace-nowrap">{dt.toISOString().slice(0,16).replace('T',' ')}</td>
                  <td className="p-2">{row.fixture.home_team} vs {row.fixture.away_team}</td>
                  <td className="p-2">{bpH} / {bpD} / {bpA}</td>
                  <td className="p-2">{fairH} / {fairD} / {fairA}</td>
                  <td className="p-2">{vH} / {vD} / {vA}</td>
                  <td className="p-2">{books}</td>
                  <td className="p-2">{bet ? 'Yes' : 'No'}</td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>
    </div>
  )
}