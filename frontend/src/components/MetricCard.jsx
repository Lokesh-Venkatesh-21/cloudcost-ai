export default function MetricCard({ label, value, sub }) {
  return (
    <div className="card">
      <div className="metric-label">{label}</div>
      <div className="metric-value">{value}</div>
      {sub && <div style={{ color: 'var(--text-dim)', fontSize: 12, marginTop: 4 }}>{sub}</div>}
    </div>
  )
}
