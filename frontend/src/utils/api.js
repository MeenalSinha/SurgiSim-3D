import axios from 'axios'

const BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'
const TOKEN_KEY = 'surgisim_token'

const api = axios.create({
  baseURL: BASE_URL,
  timeout: 15000,
  headers: { 'Content-Type': 'application/json' },
})

let _onUnauthorized = null
export function setUnauthorizedHandler(fn) {
  _onUnauthorized = fn
}

export function getStoredToken() {
  try {
    return sessionStorage.getItem(TOKEN_KEY)
  } catch {
    return null
  }
}

export function setStoredToken(token) {
  try {
    if (token) {
      sessionStorage.setItem(TOKEN_KEY, token)
    } else {
      sessionStorage.removeItem(TOKEN_KEY)
    }
  } catch {
    // Ignore storage quota/SSR errors
  }
}

api.interceptors.request.use((config) => {
  const token = getStoredToken()
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

api.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err?.response?.status === 401 && typeof _onUnauthorized === 'function') {
      setStoredToken(null)
      _onUnauthorized()
    }
    const msg =
      err?.response?.data?.detail ||
      err?.response?.data?.message ||
      err?.message ||
      'Unknown error'
    return Promise.reject(new Error(String(msg)))
  }
)

export const surgisimAPI = {
  login: (username, password) => {
    const params = new URLSearchParams()
    params.append('username', username)
    params.append('password', password)
    return api.post('/v1/token', params, {
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    })
  },
  me: () => api.get('/v1/auth/me'),
  healthCheck: () => api.get('/v1/health'),
  listOrgans: () => api.get('/v1/organs'),
  listSessions: () => api.get('/v1/sessions'),
  createSession: (sessionId, organ, age = 54, comorbidities = []) =>
    api.post('/v1/sessions', { session_id: sessionId, organ, age, comorbidities }),
  getSession: (sessionId) => api.get(`/v1/sessions/${encodeURIComponent(sessionId)}`),
  deleteSession: (sessionId) => api.delete(`/v1/sessions/${encodeURIComponent(sessionId)}`),
  loadDemoPatient: () => api.get('/v1/patient/demo'),
  loadPatient: (data) => api.post('/v1/patient/load', data),
  simulate: (x, y, z, actionType = 'incision', patientId = 'DEMO') =>
    api.post('/v1/simulate', { x, y, z, action_type: actionType, patient_id: patientId }),
  getAuditLog: (patientId = 'DEMO', page = 1, perPage = 50) =>
    api.get('/v1/audit-log', { params: { patient_id: patientId, page, per_page: perPage } }),
  reconstructCorrelation: (correlationId) =>
    api.get(`/v1/audit/reconstruct/${encodeURIComponent(correlationId)}`),
  getReport: (patientId = 'DEMO') =>
    api.get('/v1/report', { params: { patient_id: patientId } }),
  resetSimulation: (patientId = 'DEMO') =>
    api.post('/v1/reset', null, { params: { patient_id: patientId } }),
  getSystemEvents: (page = 1, perPage = 50) =>
    api.get('/v1/system-events', { params: { page, per_page: perPage } }),
}
