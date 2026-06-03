import { useEffect, useState } from 'react'
import {
  AreaChart, Area, XAxis, YAxis, Tooltip, ResponsiveContainer,
  BarChart, Bar, CartesianGrid, Legend,
} from 'recharts'
import { fetchSummary, fetchDailyCosts, fetchByService } from '../services/api.js'
import { fmtUSD, fmtPct } from '../utils/format.js'
import MetricCard from '../components/MetricCard.jsx'
import Loading from '../components/Loading.jsx'

export default function Dashboard() {
  const [summary, setSummary] = useState(null)
  const [daily, setDaily] = useState([])
  const [byService, setByService] = useState([])

  useEffect(() => {
    Promise.all([fetchSummary(), fetchDailyCosts(), fetchByService()])
      .then(([s, d, b]) => { setSummary(s); setDaily(d); setByService(b) })
      .catch(console.error)
  }, [])

  if (!summary) return <Loading />

  return (
    <div className="grid">
      <div className="grid grid-4">
        <MetricCard label="Total Spend" value={fmtUSD(summary.total_cost)} sub={`${summary.start_date} → ${summary.end_date}`} />
        <MetricCard label="Daily Average" value={fmtUSD(summary.daily_avg)} />
        <MetricCard label="Top Service" value={summary.top_services[0]?.service || '—'} sub={fmtUSD(summary.top_services[0]?.cost)} />
        <MetricCard label="Services Tracked" value={summary.top_services.length} />
      </div>

      <div className="card">
        <h3 style={{ marginTop: 0 }}>Daily Cloud Spend</h3>
        <ResponsiveContainer width="100%" height={320}>
          <AreaChart data={daily}>
            <defs>
              <linearGradient id="costFill" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="#5b8def" stopOpacity={0.6} />
                <stop offset="100%" stopColor="#5b8def" stopOpacity={0} />
              </linearGradient>
            </defs>
            <CartesianGrid stroke="#1f2a5a" strokeDasharray="3 3" />
            <XAxis dataKey="date" stroke="#8da0d4" />
            <YAxis stroke="#8da0d4" tickFormatter={(v) => `$${(v / 1000).toFixed(0)}k`} />
            <Tooltip
              contentStyle={{ background: '#111936', border: '1px solid #1f2a5a' }}
              formatter={(v) => fmtUSD(v)}
            />
            <Area type="monotone" dataKey="cost" stroke="#5b8def" fill="url(#costFill)" />
          </AreaChart>
        </ResponsiveContainer>
      </div>

      <div className="grid grid-2">
        <div className="card">
          <h3 style={{ marginTop: 0 }}>Spend by Service</h3>
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={byService.slice(0, 10)} layout="vertical">
              <CartesianGrid stroke="#1f2a5a" strokeDasharray="3 3" />
              <XAxis type="number" stroke="#8da0d4" tickFormatter={(v) => `$${(v / 1000).toFixed(0)}k`} />
              <YAxis type="category" dataKey="service" stroke="#8da0d4" width={140} />
              <Tooltip
                contentStyle={{ background: '#111936', border: '1px solid #1f2a5a' }}
                formatter={(v) => fmtUSD(v)}
              />
              <Bar dataKey="cost" fill="#5b8def" radius={[0, 4, 4, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>

        <div className="card">
          <h3 style={{ marginTop: 0 }}>Top Services</h3>
          <table>
            <thead>
              <tr><th>Service</th><th style={{ textAlign: 'right' }}>Cost</th><th style={{ textAlign: 'right' }}>Share</th></tr>
            </thead>
            <tbody>
              {summary.top_services.map((s) => (
                <tr key={s.service}>
                  <td>{s.service}</td>
                  <td style={{ textAlign: 'right' }}>{fmtUSD(s.cost)}</td>
                  <td style={{ textAlign: 'right', color: 'var(--text-dim)' }}>{fmtPct(s.pct_of_total)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}
