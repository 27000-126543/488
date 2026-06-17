import React from 'react'
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom'
import { ConfigProvider } from 'antd'
import zhCN from 'antd/locale/zh_CN'
import MainLayout from './layouts/MainLayout'
import LoginPage from './pages/Login'
import DashboardPage from './pages/Dashboard'
import MarketPage from './pages/Market'
import PortfolioPage from './pages/Portfolio'
import OrderPage from './pages/Order'
import ApprovalPage from './pages/Approval'
import RiskPage from './pages/Risk'
import EventPage from './pages/Event'
import PerformancePage from './pages/Performance'
import UserPage from './pages/User'
import { useAuthStore } from './store/auth'

const ProtectedRoute: React.FC<{ children: React.ReactNode; roles?: string[] }> = ({ children, roles }) => {
  const { isAuthenticated, user } = useAuthStore()
  if (!isAuthenticated) {
    return <Navigate to="/login" replace />
  }
  if (roles && roles.length > 0 && user?.role && !roles.includes(user.role)) {
    return <Navigate to="/dashboard" replace />
  }
  return <>{children}</>
}

const App: React.FC = () => {
  return (
    <ConfigProvider locale={zhCN} theme={{ token: { colorPrimary: '#1677ff' } }}>
      <Router>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route
            path="/dashboard"
            element={
              <ProtectedRoute>
                <MainLayout>
                  <DashboardPage />
                </MainLayout>
              </ProtectedRoute>
            }
          />
          <Route
            path="/market"
            element={
              <ProtectedRoute>
                <MainLayout>
                  <MarketPage />
                </MainLayout>
              </ProtectedRoute>
            }
          />
          <Route
            path="/portfolios"
            element={
              <ProtectedRoute>
                <MainLayout>
                  <PortfolioPage />
                </MainLayout>
              </ProtectedRoute>
            }
          />
          <Route
            path="/orders"
            element={
              <ProtectedRoute roles={['trader', 'risk_manager', 'general_manager']}>
                <MainLayout>
                  <OrderPage />
                </MainLayout>
              </ProtectedRoute>
            }
          />
          <Route
            path="/approvals"
            element={
              <ProtectedRoute roles={['risk_manager', 'general_manager']}>
                <MainLayout>
                  <ApprovalPage />
                </MainLayout>
              </ProtectedRoute>
            }
          />
          <Route
            path="/risk"
            element={
              <ProtectedRoute roles={['trader', 'risk_manager', 'general_manager']}>
                <MainLayout>
                  <RiskPage />
                </MainLayout>
              </ProtectedRoute>
            }
          />
          <Route
            path="/events"
            element={
              <ProtectedRoute roles={['trader', 'analyst', 'risk_manager', 'general_manager']}>
                <MainLayout>
                  <EventPage />
                </MainLayout>
              </ProtectedRoute>
            }
          />
          <Route
            path="/performance"
            element={
              <ProtectedRoute roles={['trader', 'analyst', 'risk_manager', 'general_manager']}>
                <MainLayout>
                  <PerformancePage />
                </MainLayout>
              </ProtectedRoute>
            }
          />
          <Route
            path="/users"
            element={
              <ProtectedRoute roles={['risk_manager', 'general_manager']}>
                <MainLayout>
                  <UserPage />
                </MainLayout>
              </ProtectedRoute>
            }
          />
          <Route path="/" element={<Navigate to="/dashboard" replace />} />
          <Route path="*" element={<Navigate to="/dashboard" replace />} />
        </Routes>
      </Router>
    </ConfigProvider>
  )
}

export default App
