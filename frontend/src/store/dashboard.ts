import { create } from 'zustand'
import { dashboardApi } from '../api/endpoints'

interface DashboardState {
  stats: any
  riskHeatmap: any[]
  tradeFrequency: any[]
  pendingQueue: any[]
  loading: boolean
  fetchStats: () => Promise<void>
  fetchRiskHeatmap: () => Promise<void>
  fetchTradeFrequency: (days?: number) => Promise<void>
  fetchPendingQueue: () => Promise<void>
}

export const useDashboardStore = create<DashboardState>((set) => ({
  stats: {},
  riskHeatmap: [],
  tradeFrequency: [],
  pendingQueue: [],
  loading: false,

  fetchStats: async () => {
    try {
      const response = await dashboardApi.getStats()
      set({ stats: response.data })
    } catch (error) {
      console.error('Failed to fetch stats:', error)
    }
  },

  fetchRiskHeatmap: async () => {
    try {
      const response = await dashboardApi.getRiskHeatmap()
      set({ riskHeatmap: response.data })
    } catch (error) {
      console.error('Failed to fetch heatmap:', error)
    }
  },

  fetchTradeFrequency: async (days = 30) => {
    try {
      const response = await dashboardApi.getTradeFrequency(days)
      set({ tradeFrequency: response.data })
    } catch (error) {
      console.error('Failed to fetch trade frequency:', error)
    }
  },

  fetchPendingQueue: async () => {
    try {
      const response = await dashboardApi.getPendingQueue()
      set({ pendingQueue: response.data })
    } catch (error) {
      console.error('Failed to fetch pending queue:', error)
    }
  },
}))
