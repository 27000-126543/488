import { create } from 'zustand'
import { dashboardApi, DashboardFilters } from '../api/endpoints'

interface DashboardState {
  stats: any
  riskHeatmap: any[]
  tradeFrequency: any[]
  pendingQueue: any[]
  marketData: any[]
  traders: any[]
  filters: DashboardFilters
  loading: boolean
  setFilters: (filters: Partial<DashboardFilters>) => void
  fetchStats: () => Promise<void>
  fetchRiskHeatmap: () => Promise<void>
  fetchTradeFrequency: (days?: number) => Promise<void>
  fetchPendingQueue: () => Promise<void>
  fetchMarketData: () => Promise<void>
  fetchTraders: () => Promise<void>
  fetchAll: () => Promise<void>
  exportSummary: () => Promise<{ success: boolean; error?: string }>
}

export const useDashboardStore = create<DashboardState>((set, get) => ({
  stats: {},
  riskHeatmap: [],
  tradeFrequency: [],
  pendingQueue: [],
  marketData: [],
  traders: [],
  filters: {},
  loading: false,

  setFilters: (newFilters) => {
    set((state) => ({ filters: { ...state.filters, ...newFilters } }))
  },

  fetchStats: async () => {
    try {
      const { filters } = get()
      const response = await dashboardApi.getStats(filters)
      set({ stats: response.data })
    } catch (error) {
      console.error('Failed to fetch stats:', error)
    }
  },

  fetchRiskHeatmap: async () => {
    try {
      const { filters } = get()
      const response = await dashboardApi.getRiskHeatmap(filters)
      set({ riskHeatmap: response.data })
    } catch (error) {
      console.error('Failed to fetch heatmap:', error)
    }
  },

  fetchTradeFrequency: async (days = 30) => {
    try {
      const { filters } = get()
      const response = await dashboardApi.getTradeFrequency(days, filters)
      set({ tradeFrequency: response.data })
    } catch (error) {
      console.error('Failed to fetch trade frequency:', error)
    }
  },

  fetchPendingQueue: async () => {
    try {
      const { filters } = get()
      const response = await dashboardApi.getPendingQueue(filters)
      set({ pendingQueue: response.data })
    } catch (error) {
      console.error('Failed to fetch pending queue:', error)
    }
  },

  fetchMarketData: async () => {
    try {
      const { filters } = get()
      const response = await dashboardApi.getMarketData(filters)
      set({ marketData: response.data })
    } catch (error) {
      console.error('Failed to fetch market data:', error)
    }
  },

  fetchTraders: async () => {
    try {
      const response = await dashboardApi.getTraders()
      set({ traders: response.data })
    } catch (error) {
      console.error('Failed to fetch traders:', error)
    }
  },

  fetchAll: async () => {
    set({ loading: true })
    try {
      await Promise.all([
        get().fetchStats(),
        get().fetchRiskHeatmap(),
        get().fetchTradeFrequency(),
        get().fetchPendingQueue(),
        get().fetchMarketData(),
      ])
    } finally {
      set({ loading: false })
    }
  },

  exportSummary: async () => {
    try {
      const { filters } = get()
      const response: any = await dashboardApi.exportSummary(filters)
      const blob = new Blob([response.data], { type: 'text/csv;charset=utf-8;' })
      const disposition = response.headers?.['content-disposition']
      let filename = `monthly_summary_${Date.now()}.csv`
      if (disposition) {
        const match = disposition.match(/filename="?([^"]+)"?/)
        if (match?.[1]) filename = match[1]
      }
      const link = document.createElement('a')
      link.href = URL.createObjectURL(blob)
      link.download = filename
      document.body.appendChild(link)
      link.click()
      document.body.removeChild(link)
      URL.revokeObjectURL(link.href)
      return { success: true }
    } catch (error: any) {
      let msg = '导出月报失败，请稍后重试'
      if (error?.response?.data instanceof Blob) {
        try {
          const text = await error.response.data.text()
          const parsed = JSON.parse(text)
          msg = parsed.detail || msg
        } catch {}
      } else if (error?.response?.data?.detail) {
        msg = error.response.data.detail
      } else if (error?.message) {
        msg = error.message
      }
      return { success: false, error: msg }
    }
  },
}))
