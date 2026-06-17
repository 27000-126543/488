import React from 'react'
import { Layout, Menu, Avatar, Dropdown, Badge, Button } from 'antd'
import {
  DashboardOutlined,
  LineChartOutlined,
  WalletOutlined,
  FileTextOutlined,
  SafetyCertificateOutlined,
  NotificationOutlined,
  FundOutlined,
  TeamOutlined,
  UserOutlined,
  LogoutOutlined,
} from '@ant-design/icons'
import { useNavigate, useLocation } from 'react-router-dom'
import { useAuthStore } from '../store/auth'

const { Header, Sider, Content } = Layout

const MainLayout: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const navigate = useNavigate()
  const location = useLocation()
  const { user, logout } = useAuthStore()

  const buildMenuItems = () => {
    const role = user?.role
    const allItems = [
      {
        key: '/dashboard',
        icon: <DashboardOutlined />,
        label: '首页大屏',
        roles: ['trader', 'analyst', 'risk_manager', 'general_manager'],
      },
      {
        key: '/market',
        icon: <LineChartOutlined />,
        label: '行情中心',
        roles: ['trader', 'analyst', 'risk_manager', 'general_manager'],
      },
      {
        key: '/portfolios',
        icon: <WalletOutlined />,
        label: '投资组合',
        roles: ['trader', 'analyst', 'risk_manager', 'general_manager'],
      },
      {
        key: '/orders',
        icon: <FileTextOutlined />,
        label: '订单管理',
        roles: ['trader', 'risk_manager', 'general_manager'],
      },
      {
        key: '/approvals',
        icon: <SafetyCertificateOutlined />,
        label: '审批中心',
        roles: ['risk_manager', 'general_manager'],
      },
      {
        key: '/risk',
        icon: <FundOutlined />,
        label: '风控监控',
        roles: ['trader', 'risk_manager', 'general_manager'],
      },
      {
        key: '/events',
        icon: <NotificationOutlined />,
        label: '事件中心',
        roles: ['trader', 'analyst', 'risk_manager', 'general_manager'],
      },
      {
        key: '/performance',
        icon: <LineChartOutlined />,
        label: '绩效分析',
        roles: ['trader', 'analyst', 'risk_manager', 'general_manager'],
      },
      {
        key: '/users',
        icon: <TeamOutlined />,
        label: '用户管理',
        roles: ['risk_manager', 'general_manager'],
      },
    ]
    return allItems
      .filter((item) => !role || item.roles.includes(role))
      .map(({ roles, ...rest }) => rest)
  }

  const menuItems = buildMenuItems()

  const userMenuItems = [
    {
      key: 'profile',
      icon: <UserOutlined />,
      label: user?.full_name || user?.username,
      disabled: true,
    },
    {
      key: 'role',
      label: `角色：${getRoleLabel(user?.role)}`,
      disabled: true,
    },
    {
      type: 'divider' as const,
    },
    {
      key: 'logout',
      icon: <LogoutOutlined />,
      label: '退出登录',
      onClick: () => {
        logout()
        navigate('/login')
      },
    },
  ]

  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Sider width={220} theme="dark" style={{ position: 'fixed', left: 0, top: 0, bottom: 0 }}>
        <div
          style={{
            height: 64,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            color: '#fff',
            fontSize: 18,
            fontWeight: 'bold',
            borderBottom: '1px solid #333',
          }}
        >
          金融风控系统
        </div>
        <Menu
          theme="dark"
          mode="inline"
          selectedKeys={[location.pathname]}
          items={menuItems}
          onClick={({ key }) => navigate(key)}
          style={{ borderRight: 0 }}
        />
      </Sider>
      <Layout style={{ marginLeft: 220 }}>
        <Header
          style={{
            background: '#fff',
            padding: '0 24px',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            boxShadow: '0 1px 4px rgba(0,21,41,.08)',
          }}
        >
          <div style={{ fontSize: 18, fontWeight: 500 }}>
            {getPageTitle(location.pathname)}
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: 16 }}>
            <Badge count={3} size="small">
              <Button
                type="text"
                icon={<NotificationOutlined style={{ fontSize: 20 }} />}
                onClick={() => navigate('/events')}
              />
            </Badge>
            <Dropdown menu={{ items: userMenuItems }} placement="bottomRight">
              <div style={{ display: 'flex', alignItems: 'center', cursor: 'pointer' }}>
                <Avatar icon={<UserOutlined />} style={{ marginRight: 8 }} />
                <span>{user?.full_name || user?.username}</span>
              </div>
            </Dropdown>
          </div>
        </Header>
        <Content style={{ margin: 16, padding: 24, background: '#fff', minHeight: 'calc(100vh - 112px)' }}>
          {children}
        </Content>
      </Layout>
    </Layout>
  )
}

function getRoleLabel(role?: string): string {
  const roleMap: Record<string, string> = {
    trader: '交易员',
    analyst: '分析师',
    risk_manager: '风控经理',
    general_manager: '总经理',
  }
  return roleMap[role || ''] || ''
}

function getPageTitle(pathname: string): string {
  const titleMap: Record<string, string> = {
    '/dashboard': '首页大屏',
    '/market': '行情中心',
    '/portfolios': '投资组合',
    '/orders': '订单管理',
    '/approvals': '审批中心',
    '/risk': '风控监控',
    '/events': '事件中心',
    '/performance': '绩效分析',
    '/users': '用户管理',
  }
  return titleMap[pathname] || '金融风控系统'
}

export default MainLayout
