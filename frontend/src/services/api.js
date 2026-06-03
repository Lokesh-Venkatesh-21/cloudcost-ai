import axios from 'axios'

const API_BASE = import.meta.env.VITE_API_BASE || '/api/v1'

export const api = axios.create({ baseURL: API_BASE, timeout: 60000 })

export const fetchSummary = () => api.get('/costs/summary').then(r => r.data)
export const fetchDailyCosts = (params = {}) => api.get('/costs/daily', { params }).then(r => r.data)
export const fetchByService = () => api.get('/costs/by-service').then(r => r.data)
export const fetchForecast = (horizon = 30) => api.get('/forecast', { params: { horizon } }).then(r => r.data)
export const fetchAnomalies = (zThreshold = 3.0) =>
  api.get('/anomalies', { params: { z_threshold: zThreshold } }).then(r => r.data)
