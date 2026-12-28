import axios from 'axios'

const API_BASE = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1'
export const BACKEND_ORIGIN = API_BASE.replace(/\/api\/v1\/?$/, '')

const api = axios.create({
  baseURL: API_BASE,
  timeout: 30000,
})

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('sarthi_token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

export function resolveMediaUrl(url) {
  if (!url) return ''
  if (url.startsWith('http://') || url.startsWith('https://') || url.startsWith('blob:')) {
    return url
  }
  return `${BACKEND_ORIGIN}${url.startsWith('/') ? '' : '/'}${url}`
}

export const authAPI = {
  register: (payload) => api.post('/auth/register', payload),
  login: (payload) => api.post('/auth/login', payload),
  me: () => api.get('/auth/me'),
  updateProfile: (payload) => api.put('/auth/profile', payload),
}

export const detectionAPI = {
  status: () => api.get('/detect/status'),
  detect: (file, confidence = 0.25) => {
    const fd = new FormData()
    fd.append('file', file)
    return api.post(`/detect?confidence=${confidence}`, fd, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
  },
  recent: (limit = 20) => api.get(`/detect/recent?limit=${limit}`),
}

export const reportsAPI = {
  create: (payload) => api.post('/reports', payload),
  myReports: (params = {}) => api.get('/reports/my', { params }),
  listAll: (params = {}) => api.get('/reports', { params }),
  getById: (id) => api.get(`/reports/${id}`),
  updateStatus: (id, payload) => api.patch(`/reports/${id}/status`, payload),
  addNote: (id, payload) => api.post(`/reports/${id}/notes`, payload),
}

export const mapAPI = {
  getMarkers: (params = {}) => api.get('/map/reports', { params }),
}

export const analyticsAPI = {
  summary: () => api.get('/analytics/summary'),
  runEtl: () => api.post('/analytics/etl/run'),
  runSpark: () => api.post('/analytics/spark/run'),
}

export const chatbotAPI = {
  ask: (payload) => api.post('/chatbot/ask', payload),
  history: (sessionId) => api.get(`/chatbot/history/${sessionId}`),
  knowledge: () => api.get('/chatbot/knowledge'),
}

export const pdfAPI = {
  downloadReportPdf: (reportId) =>
    api.get(`/pdf/report/${reportId}`, { responseType: 'blob' }),
  downloadAnalyticsPdf: () =>
    api.get('/pdf/analytics', { responseType: 'blob' }),
}

export const systemAPI = {
  status: () => api.get('/system/status'),
}

export default api

