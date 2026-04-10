import axios from 'axios'

// In production, set VITE_API_URL env var. Dev default: localhost:8000
const BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

const api = axios.create({
  baseURL: BASE_URL,
  timeout: 15000,
  headers: { 'Content-Type': 'application/json' },
})

// Request interceptor: attach token
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('surgisim_token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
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
  loadDemoPatient:  ()                           => api.get('/v1/patient/demo'),
  loadPatient:      (data)                       => api.post('/v1/patient/load', data),
  simulate:         (x, y, z, actionType = 'incision') =>
                      api.post('/v1/simulate', { x, y, z, action_type: actionType }),
  getAuditLog:      ()                           => api.get('/v1/audit-log'),
  getReport:        ()                           => api.get('/v1/report'),
  resetSimulation:  ()                           => api.post('/v1/reset'),
  healthCheck:      ()                           => api.get('/v1/health'),
  login:            (username, password)         => {
    const params = new URLSearchParams();
    params.append('username', username);
    params.append('password', password);
    return api.post('/v1/token', params, {
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' }
    });
  }
}
