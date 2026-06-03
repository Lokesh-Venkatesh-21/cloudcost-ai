import { Routes, Route, NavLink } from 'react-router-dom'
import Dashboard from './pages/Dashboard.jsx'
import Forecast from './pages/Forecast.jsx'
import Anomalies from './pages/Anomalies.jsx'
import Optimization from './pages/Optimization.jsx'

export default function App() {
  return (
    <div style={{ minHeight: '100vh' }}>
      <header style={{
        display: 'flex', alignItems: 'center', justifyContent: 'space-between',
        padding: '16px 32px', borderBottom: '1px solid var(--border)',
        background: 'var(--surface)',
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 32 }}>
          <h1 style={{ margin: 0, fontSize: 18 }}>
            <span style={{ color: 'var(--accent)' }}>◆</span> CloudCost AI
          </h1>
          <nav style={{ display: 'flex', gap: 24 }}>
            <NavLink to="/" end style={navStyle}>Dashboard</NavLink>
            <NavLink to="/forecast" style={navStyle}>Forecast</NavLink>
            <NavLink to="/anomalies" style={navStyle}>Anomalies</NavLink>
            <NavLink to="/optimization" style={navStyle}>Optimization</NavLink>
          </nav>
        </div>
        <span style={{ color: 'var(--text-dim)', fontSize: 12 }}>FinOps Forecasting Platform</span>
      </header>
      <main style={{ padding: 32, maxWidth: 1400, margin: '0 auto' }}>
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/forecast" element={<Forecast />} />
          <Route path="/anomalies" element={<Anomalies />} />
          <Route path="/optimization" element={<Optimization />} />
        </Routes>
      </main>
    </div>
  )
}

const navStyle = ({ isActive }) => ({
  color: isActive ? 'var(--text)' : 'var(--text-dim)',
  fontWeight: isActive ? 600 : 400,
  textDecoration: 'none',
})
