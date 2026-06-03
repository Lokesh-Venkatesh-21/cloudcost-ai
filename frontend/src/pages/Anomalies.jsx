import { useEffect, useState } from 'react'
import { fetchAnomalies } from '../services/api.js'
import { fmtUSD, fmtPct, fmtDate } from '../utils/format.js'
import MetricCard from '../components/MetricCard.jsx'
import Loading from '../components/Loading.jsx'

export default function Anomalies() {
  const [data, setData] = useState(null)
  const [threshold, setThreshold] = useState(3.0)

  useEffect(() => {
    fetchAnomalies(threshold).then(setData).catch(console.error)
  }, [threshold])

  if (!data) return <Loading label="Detecting anomalies…" />

  return (
    <div className="grid">
      <div className="card" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <div>
          <h2 style={{ margin: 0 }}>Cost Anomalies</h2>
          <span style={{ color: 'var(--text-dim)', fontSize: 12 }}>Isolation Forest + Rolling Z-Score</span>
        </div>
        <div>
          <label style={{ marginRight: 12, color: 'var(--text-dim)' }}>Z-threshold:</label>
          <select value={threshold} onChange={(e) => setThreshold(+e.target.value)}
            style={{ background: 'var(--surface-2)', color: 'var(--text)', border: '1px solid var(--border)', padding: '6px 12px', borderRadius: 6 }}>
            <option value={2.0}>2.0 (sensitive)</option>
            <option value={3.0}>3.0 (balanced)</option>
            <option value={4.0}>4.0 (strict)</option>
          </select>
        </div>
      </div>

      <div className="grid grid-3">
        <MetricCard label="Total Anomalies" value={data.total_detected} />
        <MetricCard label="High Severity" value={data.high_severity_count} />
        <MetricCard
          label="Total Excess Spend"
          value={fmtUSD(data.anomalies.reduce((a, x) => a + Math.max(0, x.cost - x.expected), 0))}
        />
      </div>

      <div className="card">
        <h3 style={{ marginTop: 0 }}>Detected Anomalies</h3>
        <table>
          <thead>
            <tr>
              <th>Date</th>
              <th>Severity</th>
              <th style={{ textAlign: 'right' }}>Actual</th>
              <th style={{ textAlign: 'right' }}>Expected</th>
              <th style={{ textAlign: 'right' }}>Deviation</th>
              <th>Method</th>
            </tr>
          </thead>
          <tbody>
            {data.anomalies.length === 0 && (
              <tr><td colSpan={6} style={{ textAlign: 'center', color: 'var(--text-dim)', padding: 24 }}>No anomalies detected</td></tr>
            )}
            {data.anomalies.map((a) => (
              <tr key={a.date}>
                <td>{fmtDate(a.date)}</td>
                <td><span className={`badge badge-${a.severity}`}>{a.severity}</span></td>
                <td style={{ textAlign: 'right' }}>{fmtUSD(a.cost)}</td>
                <td style={{ textAlign: 'right', color: 'var(--text-dim)' }}>{fmtUSD(a.expected)}</td>
                <td style={{ textAlign: 'right', color: a.deviation_pct > 0 ? 'var(--danger)' : 'var(--success)' }}>
                  {a.deviation_pct > 0 ? '+' : ''}{fmtPct(a.deviation_pct)}
                </td>
                <td style={{ color: 'var(--text-dim)', fontSize: 12 }}>{a.method}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
