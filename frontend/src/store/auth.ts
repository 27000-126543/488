import { create } from 'zustand'
import { UserInfo } from '../api/endpoints'
import { authApi } from '../api/endpoints'

interface AuthState {
  token: string | null
  user: UserInfo | null
  isAuthenticated: boolean
  login: (username: string, password: string) => Promise<void>
  logout: () => void
  fetchCurrentUser: () => Promise<void>
}

export const useAuthStore = create<AuthState>((set) => ({
  token: localStorage.getItem('token'),
  user: localStorage.getItem('user') ? JSON.parse(localStorage.getItem('user')!) : null,
  isAuthenticated: !!localStorage.getItem('token'),

  login: async (username: string, password: string) => {
    const response = await authApi.login({ username, password })
    const { access_token } = response.data
    localStorage.setItem('token', access_token)
    set({ token: access_token, isAuthenticated: true })

    const userResponse = await authApi.getCurrentUser()
    const user = userResponse.data
    localStorage.setItem('user', JSON.stringify(user))
    set({ user })
  },

  logout: () => {
    localStorage.removeItem('token')
    localStorage.removeItem('user')
    set({ token: null, user: null, isAuthenticated: false })
  },

  fetchCurrentUser: async () => {
    try {
      const response = await authApi.getCurrentUser()
      const user = response.data
      localStorage.setItem('user', JSON.stringify(user))
      set({ user })
    } catch (error) {
      console.error('Failed to fetch current user:', error)
    }
  },
}))
