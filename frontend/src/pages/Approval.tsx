import React, { useEffect, useState } from 'react'
import { Table, Tag, Card, Button, Modal, Form, Input, message, Space, Badge } from 'antd'
import {
  CheckOutlined,
  CloseOutlined,
  ClockCircleOutlined,
  ExclamationCircleOutlined,
} from '@ant-design/icons'
import { approvalApi } from '../api/endpoints'
import { useAuthStore } from '../store/auth'

const { TextArea } = Input

const ApprovalPage: React.FC = () => {
  const [pendingOrders, setPendingOrders] = useState<any[]>([])
  const [loading, setLoading] = useState(false)
  const [actionModalVisible, setActionModalVisible] = useState(false)
  const [selectedApproval, setSelectedApproval] = useState<any>(null)
  const [actionType, setActionType] = useState<'approve' | 'reject'>('approve')
  const [form] = Form.useForm()
  const { user } = useAuthStore()

  useEffect(() => {
    loadPendingApprovals()
    const interval = setInterval(loadPendingApprovals, 10000)
    return () => clearInterval(interval)
  }, [])

  const loadPendingApprovals = async () => {
    setLoading(true)
    try {
      const response = await approvalApi.pending()
      setPendingOrders(response.data)
    } catch (error) {
      console.error('Failed to load pending approvals:', error)
    } finally {
      setLoading(false)
    }
  }

  const handleApprove = (order: any) => {
    const currentApproval = order.approvals?.find(
      (a: any) => !a.is_approved && !a.is_rejected
    )
    setSelectedApproval(currentApproval)
    setActionType('approve')
    setActionModalVisible(true)
  }

  const handleReject = (order: any) => {
    const currentApproval = order.approvals?.find(
      (a: any) => !a.is_approved && !a.is_rejected
    )
    setSelectedApproval(currentApproval)
    setActionType('reject')
    setActionModalVisible(true)
  }

  const handleSubmit = async (values: any) => {
    if (!selectedApproval) return

    try {
      await approvalApi.action(selectedApproval.id, {
        is_approved: actionType === 'approve',
        comment: values.comment,
      })
      message.success(actionType === 'approve' ? '审批通过' : '已拒绝')
      setActionModalVisible(false)
      form.resetFields()
      loadPendingApprovals()
    } catch (error: any) {
      message.error(error.response?.data?.detail || '操作失败')
    }
  }

  const getTimeRemaining = (deadline: string) => {
    if (!deadline) return ''
    const now = new Date().getTime()
    const dead = new Date(deadline).getTime()
    const diff = dead - now

    if (diff <= 0) {
      return '已超时'
    }

    const minutes = Math.floor(diff / 60000)
    const seconds = Math.floor((diff % 60000) / 1000)
    return `${minutes}分${seconds}秒`
  }

  const columns = [
    {
      title: '订单号',
      dataIndex: 'order_no',
      key: 'order_no',
      width: 180,
      render: (text: string) => <code>{text}</code>,
    },
    {
      title: '标的',
      dataIndex: 'symbol',
      key: 'symbol',
      width: 100,
      render: (text: string, record: any) => (
        <div>
          <div style={{ fontWeight: 'bold' }}>{text}</div>
          <div style={{ fontSize: 12, color: '#999' }}>{record.symbol_name}</div>
        </div>
      ),
    },
    {
      title: '方向',
      dataIndex: 'side',
      key: 'side',
      width: 80,
      render: (side: string) => (
        <Tag color={side === 'buy' ? 'green' : 'red'}>
          {side === 'buy' ? '买入' : '卖出'}
        </Tag>
      ),
    },
    {
      title: '数量',
      dataIndex: 'quantity',
      key: 'quantity',
      width: 100,
      align: 'right' as const,
      render: (val: number) => val?.toLocaleString(),
    },
    {
      title: '金额',
      dataIndex: 'total_amount',
      key: 'total_amount',
      width: 140,
      align: 'right' as const,
      render: (val: number) => `$${val?.toLocaleString()}`,
    },
    {
      title: '当前审批级别',
      dataIndex: 'current_level',
      key: 'current_level',
      width: 140,
      render: (level: string) => {
        const levelMap: Record<string, { color: string; text: string }> = {
          dept_head: { color: 'blue', text: '部门主管' },
          risk_committee: { color: 'orange', text: '风控委员会' },
          cro: { color: 'red', text: '首席风险官' },
        }
        const info = levelMap[level] || { color: 'default', text: level }
        return <Tag color={info.color}>{info.text}</Tag>
      },
    },
    {
      title: '交易员',
      dataIndex: 'trader',
      key: 'trader',
      width: 100,
    },
    {
      title: '剩余时间',
      dataIndex: 'deadline',
      key: 'deadline',
      width: 140,
      render: (deadline: string, record: any) => {
        const remaining = getTimeRemaining(deadline)
        const isUrgent = remaining === '已超时' || remaining.startsWith('0分')
        return (
          <Space>
            <ClockCircleOutlined style={{ color: isUrgent ? '#ff4d4f' : '#faad14' }} />
            <span style={{ color: isUrgent ? '#ff4d4f' : undefined }}>{remaining}</span>
            {record.status === 'escalated' && (
              <Badge status="warning" text="已升级" />
            )}
          </Space>
        )
      },
    },
    {
      title: '操作',
      key: 'actions',
      width: 180,
      fixed: 'right' as const,
      render: (_: any, record: any) => (
        <Space>
          <Button
            type="primary"
            size="small"
            icon={<CheckOutlined />}
            onClick={() => handleApprove(record)}
          >
            通过
          </Button>
          <Button
            danger
            size="small"
            icon={<CloseOutlined />}
            onClick={() => handleReject(record)}
          >
            拒绝
          </Button>
        </Space>
      ),
    },
  ]

  return (
    <div>
      <Card
        title="待审批订单"
        extra={
          <Space>
            <Badge count={pendingOrders.length} size="small" style={{ marginRight: 8 }} />
            <span style={{ color: '#666' }}>待审批订单</span>
          </Space>
        }
      >
        {pendingOrders.length === 0 ? (
          <div style={{ textAlign: 'center', padding: '60px 0', color: '#999' }}>
            <ExclamationCircleOutlined style={{ fontSize: 48, marginBottom: 16 }} />
            <div>暂无待审批订单</div>
          </div>
        ) : (
          <Table
            columns={columns}
            dataSource={pendingOrders}
            rowKey="id"
            loading={loading}
            pagination={{
              pageSize: 10,
              showSizeChanger: true,
            }}
          />
        )}
      </Card>

      <Modal
        title={actionType === 'approve' ? '审批通过' : '拒绝审批'}
        open={actionModalVisible}
        onCancel={() => setActionModalVisible(false)}
        footer={null}
      >
        <Form form={form} layout="vertical" onFinish={handleSubmit}>
          <Form.Item label="审批意见" name="comment">
            <TextArea rows={4} placeholder="请输入审批意见（选填）" />
          </Form.Item>
          <Form.Item style={{ textAlign: 'right', marginBottom: 0 }}>
            <Space>
              <Button onClick={() => setActionModalVisible(false)}>取消</Button>
              <Button
                type={actionType === 'approve' ? 'primary' : 'default'}
                danger={actionType === 'reject'}
                htmlType="submit"
              >
                {actionType === 'approve' ? '确认通过' : '确认拒绝'}
              </Button>
            </Space>
          </Form.Item>
        </Form>
      </Modal>
    </div>
  )
}

export default ApprovalPage
