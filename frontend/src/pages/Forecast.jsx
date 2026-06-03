import { useEffect, useState } from 'react'
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip,
  ResponsiveContainer, Legend, Area, ComposedChart,
} from 'recharts'
import { fetchForecast } from '../services/api.js'
import { fmtUSD } from '../utils/format.js'
import MetricCard from '../components/MetricCard.jsx'
import Loading from '../components/Loading.jsx'

export default function Forecast() {
  const [horizon, setHorizon] = useState(30)
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    setLoading(true)
    fetchForecast(horizon).then(d => { setData(d); setLoading(false) }).catch(console.error)
  }, [horizon])

  if (loading || !data) return <Loading label="Training forecast model…" />

  // Merge history + forecast on a single timeline
  const series = [
    ...data.history.map(p => ({ date: p.date, actual: p.cost })),
    ...data.forecast.map(p => ({
      date: p.date, yhat: p.yhat, lower: p.yhat_lower, upper: p.yhat_upper,
    })),
  ]
  const forecastTotal = data.forecast.reduce((acc, p) => acc + p.yhat, 0)
  const last30Hist = data.history.slice(-30).reduce((a, p) => a + p.cost, 0)

  return (
    <div className="grid">
      <div className="card" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <div>
          <h2 style={{ margin: 0 }}>Cost Forecast</h2>
          <span style={{ color: 'var(--text-dim)', fontSize: 12 }}>Prophet + XGBoost ensemble</span>
        </div>
        <div>
          <label style={{ marginRight: 12, color: 'var(--text-dim)' }}>Horizon:</label>
          <select value={horizon} onChange={(e) => setHorizon(+e.target.value)}
            style={{ background: 'var(--surface-2)', color: 'var(--text)', border: '1px solid var(--border)', padding: '6px 12px', borderRadius: 6 }}>
            <option value={7}>7 days</option>
            <option value={30}>30 days</option>
            <option value={60}>60 days</option>
            <option value={90}>90 days</option>
          </select>
        </div>
      </div>

      <div className="grid grid-3">
        <MetricCard label={`Forecasted (next ${horizon}d)`} value={fmtUSD(forecastTotal)} />
        <MetricCard label="Last 30d Actual" value={fmtUSD(last30Hist)} />
        <MetricCard
          label="Model MAPE"
          value={`${(data.metrics.mape || 0).toFixed(2)}%`}
          sub={`MAE ${fmtUSD(data.metrics.mae)} • RMSE ${fmtUSD(data.metrics.rmse)}`}
        />
      </div>

      <div className="card">
        <h3 style={{ marginTop: 0 }}>Actual vs Forecast</h3>
        <ResponsiveContainer width="100%" height={380}>
          <ComposedChart data={series}>
            <CartesianGrid stroke="#1f2a5a" strokeDasharray="3 3" />
            <XAxis dataKey="date" stroke="#8da0d4" />
            <YAxis stroke="#8da0d4" tickFormatter={(v) => `$${(v / 1000).toFixed(0)}k`} />
            <Tooltip
              contentStyle={{ background: '#111936', border: '1px solid #1f2a5a' }}
              formatter={(v) => v ? fmtUSD(v) : '—'}
            />
            <Legend />
            <Area type="monotone" dataKey="upper" stroke="none" fill="#5b8def" fillOpacity={0.15} name="Upper bound" />
            <Area type="monotone" dataKey="lower" stroke="none" fill="#5b8def" fillOpacity={0.15} name="Lower bound" />
            <Line type="monotone" dataKey="actual" stroke="#3ecf8e" strokeWidth={2} dot={false} name="Actual" />
            <Line type="monotone" dataKey="yhat" stroke="#5b8def" strokeWidth={2} dot={false} strokeDasharray="5 5" name="Forecast" />
          </ComposedChart>
        </ResponsiveContainer>
      </div>
    </div>
  )
}
