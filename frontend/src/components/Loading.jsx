export default function Loading({ label = 'Loading…' }) {
  return (
    <div className="card" style={{ textAlign: 'center', color: 'var(--text-dim)' }}>
      {label}
    </div>
  )
}
