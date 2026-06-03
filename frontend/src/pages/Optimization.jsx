import { useEffect, useMemo, useState } from 'react'
import {
  Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from 'recharts'
import {
  fetchCapacityPlan,
  fetchPricingOptimization,
  fetchRevenueOptimization,
  fetchUnitEconomics,
  fetchWhatIf,
} from '../services/api.js'
import { fmtPct, fmtUSD } from '../utils/format.js'
import MetricCard from '../components/MetricCard.jsx'
import Loading from '../components/Loading.jsx'

export default function Optimization() {
  const [unit, setUnit] = useState(null)
  const [pricing, setPricing] = useState(null)
  const [capacity, setCapacity] = useState(null)
  const [revenue, setRevenue] = useState(null)
  const [scenario, setScenario] = useState(null)
  const [service, setService] = useState('AmazonEC2')
  const [growth, setGrowth] = useState(20)
  const [commitment, setCommitment] = useState(60)

  useEffect(() => {
    Promise.all([
      fetchUnitEconomics(),
      fetchPricingOptimization(),
      fetchCapacityPlan(),
      fetchRevenueOptimization(),
    ]).then(([u, p, c, r]) => {
      setUnit(u)
      setPricing(p)
      setCapacity(c)
      setRevenue(r)
      setService(u.by_service[0]?.service || 'AmazonEC2')
    }).catch(console.error)
  }, [])

  useEffect(() => {
    if (!service) return
    fetchWhatIf({
      service,
      usage_growth_pct: growth / 100,
      commitment_coverage_pct: commitment / 100,
    }).then(setScenario).catch(console.error)
  }, [service, growth, commitment])

  const services = useMemo(() => unit?.by_service.map((x) => x.service) || [], [unit])
  if (!unit || !pricing || !capacity || !revenue || !scenario) {
    return <Loading label="Optimizing cloud economics..." />
  }

  const topSavings = pricing.opportunities.slice(0, 6)
  const capacityRows = capacity.plans.slice(0, 8)
  const marginRows = revenue.services.slice(0, 8)

  return (
    <div className="grid">
      <div className="card" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 24 }}>
        <div>
          <h2 style={{ margin: 0 }}>Cloud Economics Optimization</h2>
          <span style={{ color: 'var(--text-dim)', fontSize: 12 }}>Pricing, capacity, margin, and resource allocation</span>
        </div>
        <div style={{ display: 'flex', gap: 12, alignItems: 'center' }}>
          <select value={service} onChange={(e) => setService(e.target.value)}
            style={{ background: 'var(--surface-2)', color: 'var(--text)', border: '1px solid var(--border)', padding: '6px 12px', borderRadius: 6 }}>
            {services.map((s) => <option key={s} value={s}>{s}</option>)}
          </select>
        </div>
      </div>

      <div className="grid grid-4">
        <MetricCard label="Gross Margin" value={fmtUSD(revenue.gross_margin)} sub={fmtPct(revenue.gross_margin_pct)} />
        <MetricCard label="Savings Opportunity" value={fmtUSD(pricing.total_estimated_savings)} />
        <MetricCard label="High Capacity Risk" value={capacity.high_risk_count} />
        <MetricCard label="Avg Unit Cost" value={fmtUSD(unit.avg_cost_per_unit, 4)} />
      </div>

      <div className="grid grid-2">
        <div className="card">
          <h3 style={{ marginTop: 0 }}>Pricing Savings by Service</h3>
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={topSavings}>
              <CartesianGrid stroke="#1f2a5a" strokeDasharray="3 3" />
              <XAxis dataKey="service" stroke="#8da0d4" />
              <YAxis stroke="#8da0d4" tickFormatter={(v) => `$${(v / 1000).toFixed(0)}k`} />
              <Tooltip contentStyle={{ background: '#111936', border: '1px solid #1f2a5a' }} formatter={(v) => fmtUSD(v)} />
              <Bar dataKey="estimated_savings" name="Estimated savings" fill="#3ecf8e" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>

        <div className="card">
          <h3 style={{ marginTop: 0 }}>Capacity Headroom</h3>
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={capacityRows}>
              <CartesianGrid stroke="#1f2a5a" strokeDasharray="3 3" />
              <XAxis dataKey="service" stroke="#8da0d4" />
              <YAxis stroke="#8da0d4" tickFormatter={(v) => `${v.toFixed(0)}%`} />
              <Tooltip contentStyle={{ background: '#111936', border: '1px solid #1f2a5a' }} formatter={(v) => `${Number(v).toFixed(1)}%`} />
              <Bar dataKey="headroom_pct" name="Headroom" fill="#5b8def" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="grid grid-2">
        <div className="card">
          <h3 style={{ marginTop: 0 }}>Revenue vs Cost</h3>
          <ResponsiveContainer width="100%" height={320}>
            <BarChart data={marginRows}>
              <CartesianGrid stroke="#1f2a5a" strokeDasharray="3 3" />
              <XAxis dataKey="service" stroke="#8da0d4" />
              <YAxis stroke="#8da0d4" tickFormatter={(v) => `$${(v / 1000).toFixed(0)}k`} />
              <Tooltip contentStyle={{ background: '#111936', border: '1px solid #1f2a5a' }} formatter={(v) => fmtUSD(v)} />
              <Legend />
              <Bar dataKey="revenue" fill="#5b8def" name="Revenue" />
              <Bar dataKey="cost" fill="#ef5b6c" name="Cost" />
            </BarChart>
          </ResponsiveContainer>
        </div>

        <div className="card">
          <h3 style={{ marginTop: 0 }}>What-If Scenario</h3>
          <div className="grid" style={{ gap: 18 }}>
            <label>
              <span style={{ color: 'var(--text-dim)', display: 'block', marginBottom: 6 }}>Usage growth: {growth}%</span>
              <input type="range" min="-20" max="100" value={growth} onChange={(e) => setGrowth(+e.target.value)} style={{ width: '100%' }} />
            </label>
            <label>
              <span style={{ color: 'var(--text-dim)', display: 'block', marginBottom: 6 }}>Commitment coverage: {commitment}%</span>
              <input type="range" min="0" max="100" value={commitment} onChange={(e) => setCommitment(+e.target.value)} style={{ width: '100%' }} />
            </label>
            <div className="grid grid-2">
              <MetricCard label="Projected Cost" value={fmtUSD(scenario.projected_cost)} sub={`was ${fmtUSD(scenario.current_cost)}`} />
              <MetricCard label="Projected Margin" value={fmtUSD(scenario.projected_margin)} sub={fmtPct(scenario.projected_margin_pct)} />
            </div>
            <table>
              <tbody>
                <tr><th>Projected Usage</th><td style={{ textAlign: 'right' }}>{scenario.projected_usage.toLocaleString(undefined, { maximumFractionDigits: 0 })}</td></tr>
                <tr><th>Projected Revenue</th><td style={{ textAlign: 'right' }}>{fmtUSD(scenario.projected_revenue)}</td></tr>
                <tr><th>Commitment Savings</th><td style={{ textAlign: 'right', color: 'var(--success)' }}>{fmtUSD(scenario.estimated_savings_vs_no_commit)}</td></tr>
              </tbody>
            </table>
          </div>
        </div>
      </div>

      <div className="card">
        <h3 style={{ marginTop: 0 }}>Top Pricing Actions</h3>
        <table>
          <thead>
            <tr>
              <th>Service</th>
              <th>Recommendation</th>
              <th style={{ textAlign: 'right' }}>Current Cost</th>
              <th style={{ textAlign: 'right' }}>Optimized Cost</th>
              <th style={{ textAlign: 'right' }}>Savings</th>
            </tr>
          </thead>
          <tbody>
            {topSavings.map((x) => (
              <tr key={x.service}>
                <td>{x.service}</td>
                <td style={{ color: 'var(--text-dim)' }}>{x.recommendation}</td>
                <td style={{ textAlign: 'right' }}>{fmtUSD(x.current_cost)}</td>
                <td style={{ textAlign: 'right' }}>{fmtUSD(x.optimized_cost)}</td>
                <td style={{ textAlign: 'right', color: 'var(--success)' }}>{fmtUSD(x.estimated_savings)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
