import api from './index'

export interface LoginData {
  username: string
  password: string
}

export interface UserInfo {
  id: number
  username: string
  email: string
  full_name: string
  role: string
  is_active: boolean
  created_at: string
}

export const authApi = {
  login: (data: LoginData) => {
    const formData = new FormData()
    formData.append('username', data.username)
    formData.append('password', data.password)
    return api.post('/auth/login', formData)
  },

  getCurrentUser: () => {
    return api.get<UserInfo>('/auth/me')
  },
}

export const portfolioApi = {
  list: () => api.get('/portfolios'),
  create: (data: any) => api.post('/portfolios', data),
  get: (id: number) => api.get(`/portfolios/${id}`),
  update: (id: number, data: any) => api.put(`/portfolios/${id}`, data),
  addPosition: (id: number, data: any) => api.post(`/portfolios/${id}/positions`, data),
}

export const marketDataApi = {
  list: (marketType?: string) => {
    const params = marketType ? { market_type: marketType } : {}
    return api.get('/market-data', { params })
  },
  get: (symbol: string) => api.get(`/market-data/${symbol}`),
  search: (keyword: string) => api.get(`/market-data/search/${keyword}`),
}

export const orderApi = {
  list: (status?: string) => {
    const params = status ? { status } : {}
    return api.get('/orders', { params })
  },
  create: (data: any) => api.post('/orders', data),
  get: (id: number) => api.get(`/orders/${id}`),
  execute: (id: number) => api.post(`/orders/${id}/execute`),
}

export const approvalApi = {
  pending: () => api.get('/approvals/pending'),
  action: (id: number, data: any) => api.post(`/approvals/${id}/action`, data),
  getByOrder: (orderId: number) => api.get(`/approvals/order/${orderId}`),
}

export const riskApi = {
  getPortfolioRisk: (portfolioId: number) => api.get(`/risk/portfolio/${portfolioId}`),
  refreshRisk: (portfolioId: number) => api.post(`/risk/portfolio/${portfolioId}/refresh`),
  getAlerts: (portfolioId: number) => api.get(`/risk/portfolio/${portfolioId}/alerts`),
  getHedgeSuggestions: (portfolioId: number) => api.get(`/risk/portfolio/${portfolioId}/hedge-suggestions`),
  getHistory: (portfolioId: number) => api.get(`/risk/portfolio/${portfolioId}/history`),
}

export const eventApi = {
  getEvents: (limit = 20, severity?: string) => {
    const params: any = { limit }
    if (severity) params.severity = severity
    return api.get('/events/events', { params })
  },
  generateEvent: () => api.post('/events/events/generate'),
  getSentiment: () => api.get('/events/sentiment'),
  getEconomicCalendar: (days = 7) => api.get('/events/economic-calendar', { params: { days } }),
  getAlerts: (unreadOnly = false, limit = 50) => {
    const params = { unread_only: unreadOnly, limit }
    return api.get('/events/alerts', { params })
  },
  markAlertRead: (id: number) => api.post(`/events/alerts/${id}/read`),
  markAllRead: () => api.post('/events/alerts/read-all'),
}

export const recommendationApi = {
  getRecommendations: (portfolioId: number) => api.get(`/recommendations/portfolio/${portfolioId}`),
  getHistory: (portfolioId: number, limit = 20) => api.get(`/recommendations/portfolio/${portfolioId}/history`, { params: { limit } }),
}

export const performanceApi = {
  getOverview: (portfolioId: number) => api.get(`/performance/portfolio/${portfolioId}/overview`),
  getReturns: (portfolioId: number, period = '1M') => api.get(`/performance/portfolio/${portfolioId}/returns`, { params: { period } }),
  getAllocation: (portfolioId: number) => api.get(`/performance/portfolio/${portfolioId}/allocation`),
  backtest: (data: any) => api.post('/performance/backtest', data),
}

export interface DashboardFilters {
  market_type?: string
  currency?: string
  trader_id?: number
}

export const dashboardApi = {
  getStats: (filters?: DashboardFilters) => api.get('/dashboard/stats', { params: filters }),
  getRiskHeatmap: (filters?: DashboardFilters) => api.get('/dashboard/risk-heatmap', { params: filters }),
  getTradeFrequency: (days = 30, filters?: DashboardFilters) => api.get('/dashboard/trade-frequency', { params: { days, ...filters } }),
  getPendingQueue: (filters?: DashboardFilters) => api.get('/dashboard/pending-queue', { params: filters }),
  getMarketData: (filters?: DashboardFilters) => api.get('/dashboard/market-data', { params: filters }),
  getTraders: () => api.get('/dashboard/traders'),
  exportSummary: (filters?: DashboardFilters) =>
    api.get('/dashboard/summary/export', {
      params: filters,
      responseType: 'blob',
    }),
}

export const userApi = {
  list: () => api.get('/users'),
  create: (data: any) => api.post('/users', data),
  update: (id: number, data: any) => api.put(`/users/${id}`, data),
  get: (id: number) => api.get(`/users/${id}`),
}
