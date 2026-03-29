import axios from 'axios'

// In production, set VITE_API_URL env var. Dev default: localhost:8000
const BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

const api = axios.create({
  baseURL: BASE_URL,
  timeout: 15000,
  headers: { 'Content-Type': 'application/json' },
})

// Response interceptor: normalize errors
api.interceptors.response.use(
  (res) => res,
  (err) => {
    const msg =
      err?.response?.data?.detail ||
      err?.response?.data?.message ||
      err?.message ||
      'Unknown error'
    return Promise.reject(new Error(String(msg)))
  }
)

export const surgisimAPI = {
  loadDemoPatient:  ()                           => api.get('/patient/demo'),
  loadPatient:      (data)                       => api.post('/patient/load', data),
  simulate:         (x, y, z, actionType = 'incision') =>
                      api.post('/simulate', { x, y, z, action_type: actionType }),
  getAuditLog:      ()                           => api.get('/audit-log'),
  getReport:        ()                           => api.get('/report'),
  resetSimulation:  ()                           => api.post('/reset'),
  healthCheck:      ()                           => api.get('/health'),
}
