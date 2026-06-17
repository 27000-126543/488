import React, { useState } from 'react'
import { Form, Input, Button, Card, message, Tabs } from 'antd'
import { UserOutlined, LockOutlined } from '@ant-design/icons'
import { useNavigate } from 'react-router-dom'
import { useAuthStore } from '../store/auth'

const LoginPage: React.FC = () => {
  const navigate = useNavigate()
  const { login } = useAuthStore()
  const [loading, setLoading] = useState(false)

  const onFinish = async (values: any) => {
    setLoading(true)
    try {
      await login(values.username, values.password)
      message.success('登录成功')
      navigate('/dashboard')
    } catch (error: any) {
      message.error(error.response?.data?.detail || '登录失败')
    } finally {
      setLoading(false)
    }
  }

  const quickLogin = async (username: string, password: string) => {
    setLoading(true)
    try {
      await login(username, password)
      message.success('登录成功')
      navigate('/dashboard')
    } catch (error: any) {
      message.error(error.response?.data?.detail || '登录失败')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div
      style={{
        minHeight: '100vh',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        background: 'linear-gradient(135deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%)',
      }}
    >
      <div style={{ width: 400 }}>
        <div style={{ textAlign: 'center', marginBottom: 30 }}>
          <h1 style={{ color: '#fff', fontSize: 32, marginBottom: 8 }}>金融交易风控系统</h1>
          <p style={{ color: 'rgba(255,255,255,0.7)', fontSize: 14 }}>
            全球市场 · 智能风控 · 实时监控
          </p>
        </div>
        <Card bordered={false} style={{ borderRadius: 8, boxShadow: '0 4px 20px rgba(0,0,0,0.3)' }}>
          <Form
            name="login"
            onFinish={onFinish}
            autoComplete="off"
            size="large"
          >
            <Form.Item
              name="username"
              rules={[{ required: true, message: '请输入用户名' }]}
            >
              <Input
                prefix={<UserOutlined />}
                placeholder="用户名"
              />
            </Form.Item>

            <Form.Item
              name="password"
              rules={[{ required: true, message: '请输入密码' }]}
            >
              <Input.Password
                prefix={<LockOutlined />}
                placeholder="密码"
              />
            </Form.Item>

            <Form.Item style={{ marginBottom: 0 }}>
              <Button
                type="primary"
                htmlType="submit"
                loading={loading}
                style={{ width: '100%', height: 44 }}
              >
                登录
              </Button>
            </Form.Item>
          </Form>

          <div style={{ marginTop: 20 }}>
            <div style={{ color: '#999', fontSize: 12, marginBottom: 8 }}>快速登录：</div>
            <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
              <Button size="small" onClick={() => quickLogin('admin', 'admin123')}>总经理</Button>
              <Button size="small" onClick={() => quickLogin('risk_manager', 'risk123')}>风控经理</Button>
              <Button size="small" onClick={() => quickLogin('analyst', 'analyst123')}>分析师</Button>
              <Button size="small" onClick={() => quickLogin('trader1', 'trader123')}>交易员</Button>
            </div>
          </div>
        </Card>
      </div>
    </div>
  )
}

export default LoginPage
