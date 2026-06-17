import React, { useEffect, useState } from 'react'
import {
  Table,
  Tag,
  Card,
  Button,
  Modal,
  Form,
  Input,
  Select,
  Switch,
  message,
  Space,
  Popconfirm,
} from 'antd'
import { PlusOutlined, EditOutlined, UserOutlined } from '@ant-design/icons'
import { userApi } from '../api/endpoints'

const { Option } = Select

const UserPage: React.FC = () => {
  const [users, setUsers] = useState<any[]>([])
  const [loading, setLoading] = useState(false)
  const [modalVisible, setModalVisible] = useState(false)
  const [editingUser, setEditingUser] = useState<any>(null)
  const [form] = Form.useForm()

  useEffect(() => {
    loadUsers()
  }, [])

  const loadUsers = async () => {
    setLoading(true)
    try {
      const response = await userApi.list()
      setUsers(response.data)
    } catch (error) {
      console.error('Failed to load users:', error)
    } finally {
      setLoading(false)
    }
  }

  const handleCreate = () => {
    setEditingUser(null)
    form.resetFields()
    setModalVisible(true)
  }

  const handleEdit = (user: any) => {
    setEditingUser(user)
    form.setFieldsValue({
      username: user.username,
      email: user.email,
      full_name: user.full_name,
      role: user.role,
      is_active: user.is_active,
    })
    setModalVisible(true)
  }

  const handleSubmit = async (values: any) => {
    try {
      if (editingUser) {
        await userApi.update(editingUser.id, values)
        message.success('更新成功')
      } else {
        await userApi.create(values)
        message.success('创建成功')
      }
      setModalVisible(false)
      form.resetFields()
      loadUsers()
    } catch (error: any) {
      message.error(error.response?.data?.detail || '操作失败')
    }
  }

  const getRoleColor = (role: string) => {
    const colors: Record<string, string> = {
      trader: 'blue',
      analyst: 'cyan',
      risk_manager: 'orange',
      general_manager: 'purple',
    }
    return colors[role] || 'default'
  }

  const getRoleText = (role: string) => {
    const texts: Record<string, string> = {
      trader: '交易员',
      analyst: '分析师',
      risk_manager: '风控经理',
      general_manager: '总经理',
    }
    return texts[role] || role
  }

  const columns = [
    {
      title: '用户名',
      dataIndex: 'username',
      key: 'username',
      width: 120,
      render: (text: string) => (
        <Space>
          <UserOutlined />
          <strong>{text}</strong>
        </Space>
      ),
    },
    {
      title: '姓名',
      dataIndex: 'full_name',
      key: 'full_name',
      width: 120,
    },
    {
      title: '邮箱',
      dataIndex: 'email',
      key: 'email',
      width: 200,
    },
    {
      title: '角色',
      dataIndex: 'role',
      key: 'role',
      width: 120,
      render: (role: string) => (
        <Tag color={getRoleColor(role)}>{getRoleText(role)}</Tag>
      ),
    },
    {
      title: '状态',
      dataIndex: 'is_active',
      key: 'is_active',
      width: 100,
      render: (active: boolean) => (
        <Tag color={active ? 'green' : 'red'}>
          {active ? '启用' : '禁用'}
        </Tag>
      ),
    },
    {
      title: '创建时间',
      dataIndex: 'created_at',
      key: 'created_at',
      width: 180,
      render: (time: string) => new Date(time).toLocaleString('zh-CN'),
    },
    {
      title: '操作',
      key: 'actions',
      width: 150,
      render: (_: any, record: any) => (
        <Space>
          <Button
            type="link"
            size="small"
            icon={<EditOutlined />}
            onClick={() => handleEdit(record)}
          >
            编辑
          </Button>
          <Popconfirm
            title="确定要切换用户状态吗？"
            onConfirm={() => toggleUserStatus(record)}
          >
            <Button type="link" size="small">
              {record.is_active ? '禁用' : '启用'}
            </Button>
          </Popconfirm>
        </Space>
      ),
    },
  ]



  const toggleUserStatus = async (user: any) => {
    userApi
      .update(user.id, { is_active: !user.is_active })
      .then(() => {
        message.success('状态已更新')
        loadUsers()
      })
      .catch((error) => {
        message.error('操作失败')
      })
  }

  const rolePermissions = {
    trader: ['查看自己的组合', '下单交易', '查看行情'],
    analyst: ['查看所有组合', '查看行情', '生成分析报告'],
    risk_manager: ['查看所有组合', '审批订单', '风控监控', '用户管理（部分）'],
    general_manager: ['全部权限', '用户管理', '系统设置'],
  }

  return (
    <div>
      <Card
      title="用户管理"
      extra={
        <Button type="primary" icon={<PlusOutlined />} onClick={handleCreate}>
          新建用户
        </Button>
      }
    >
      <Table
        columns={columns}
        dataSource={users}
        rowKey="id"
        loading={loading}
        pagination={{
          pageSize: 10,
          showSizeChanger: true,
        }}
      />
    </Card>

    <Card title="角色权限说明" style={{ marginTop: 16 }}>
      <div style={{ display: 'flex', flexWrap: 'wrap', gap: 16 }}>
        {Object.entries(rolePermissions).map(([role, permissions]) => (
          <Card key={role} size="small" style={{ width: 240 }} title={
            <Space>
              <Tag color={getRoleColor(role)}>{getRoleText(role)}</Tag>
            </Space>
          }>
            <ul style={{ paddingLeft: 20, margin: 0 }}>
              {permissions.map((p, i) => (
                <li key={i} style={{ marginBottom: 4 }}>{p}</li>
              ))}
            </ul>
          </Card>
        ))}
      </div>
    </Card>

    <Modal
      title={editingUser ? '编辑用户' : '新建用户'}
      open={modalVisible}
      onCancel={() => setModalVisible(false)}
      footer={null}
      width={500}
    >
      <Form form={form} layout="vertical" onFinish={handleSubmit}>
        {!editingUser && (
          <Form.Item
            label="用户名"
            name="username"
            rules={[{ required: true, message: '请输入用户名' }]}
          >
            <Input placeholder="请输入用户名" />
          </Form.Item>
        )}
        <Form.Item
          label="邮箱"
          name="email"
          rules={[{ required: true, message: '请输入邮箱' }]}
        >
          <Input placeholder="请输入邮箱" />
        </Form.Item>
        <Form.Item label="姓名" name="full_name">
          <Input placeholder="请输入姓名" />
        </Form.Item>
        <Form.Item
          label="角色"
          name="role"
          rules={[{ required: true, message: '请选择角色' }]}
        >
          <Select>
            <Option value="trader">交易员</Option>
            <Option value="analyst">分析师</Option>
            <Option value="risk_manager">风控经理</Option>
            <Option value="general_manager">总经理</Option>
          </Select>
        </Form.Item>
        {!editingUser && (
          <Form.Item
            label="密码"
            name="password"
            rules={[{ required: true, message: '请输入密码' }]}
          >
            <Input.Password placeholder="请输入密码" />
          </Form.Item>
        )}
        {editingUser && (
          <Form.Item label="启用状态" name="is_active" valuePropName="checked">
            <Switch />
          </Form.Item>
        )}
        <Form.Item style={{ textAlign: 'right', marginBottom: 0 }}>
          <Space>
            <Button onClick={() => setModalVisible(false)}>取消</Button>
            <Button type="primary" htmlType="submit">
              确定
            </Button>
          </Space>
        </Form.Item>
      </Form>
    </Modal>
    </div>
  )
}

export default UserPage
