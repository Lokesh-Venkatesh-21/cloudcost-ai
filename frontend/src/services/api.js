import axios from 'axios'

const API_BASE = import.meta.env.VITE_API_BASE || '/api/v1'

export const api = axios.create({ baseURL: API_BASE, timeout: 60000 })

export const fetchSummary = () => api.get('/costs/summary').then(r => r.data)
export const fetchDailyCosts = (params = {}) => api.get('/costs/daily', { params }).then(r => r.data)
export const fetchByService = () => api.get('/costs/by-service').then(r => r.data)
export const fetchForecast = (horizon = 30) => api.get('/forecast', { params: { horizon } }).then(r => r.data)
export const fetchAnomalies = (zThreshold = 3.0) =>
  api.get('/anomalies', { params: { z_threshold: zThreshold } }).then(r => r.data)
export const fetchUnitEconomics = () => api.get('/analytics/unit-economics').then(r => r.data)
export const fetchPricingOptimization = (targetCommitmentPct = 0.85) =>
  api.get('/analytics/pricing-optimization', { params: { target_commitment_pct: targetCommitmentPct } }).then(r => r.data)
export const fetchCapacityPlan = (forecastGrowthPct = 0.45, targetUtilizationPct = 0.72) =>
  api.get('/analytics/capacity-plan', { params: { forecast_growth_pct: forecastGrowthPct, target_utilization_pct: targetUtilizationPct } }).then(r => r.data)
export const fetchRevenueOptimization = () => api.get('/analytics/revenue-optimization').then(r => r.data)
export const fetchWhatIf = (params) => api.get('/analytics/what-if', { params }).then(r => r.data)
