import React, { useEffect, useState } from 'react'
import { Table, Tag, Card, Select, Button, Space, Modal, message, Descriptions } from 'antd'
import { EyeOutlined, PlayCircleOutlined } from '@ant-design/icons'
import { orderApi, approvalApi } from '../api/endpoints'
import { useAuthStore } from '../store/auth'

const { Option } = Select

const OrderPage: React.FC = () => {
  const [orders, setOrders] = useState<any[]>([])
  const [loading, setLoading] = useState(false)
  const [status, setStatus] = useState<string>('')
  const [detailVisible, setDetailVisible] = useState(false)
  const [selectedOrder, setSelectedOrder] = useState<any>(null)
  const [approvals, setApprovals] = useState<any[]>([])
  const { user } = useAuthStore()

  useEffect(() => {
    loadOrders()
  }, [status])

  const loadOrders = async () => {
    setLoading(true)
    try {
      const response = await orderApi.list(status || undefined)
      setOrders(response.data)
    } catch (error) {
      console.error('Failed to load orders:', error)
    } finally {
      setLoading(false)
    }
  }

  const getStatusColor = (status: string) => {
    const colors: Record<string, string> = {
      pending_approval: 'orange',
      approving: 'blue',
      approved: 'green',
      rejected: 'red',
      executed: 'green',
      cancelled: 'default',
      escalated: 'red',
    }
    return colors[status] || 'default'
  }

  const getStatusText = (status: string) => {
    const texts: Record<string, string> = {
      pending_approval: '待审批',
      approving: '审批中',
      approved: '已通过',
      rejected: '已拒绝',
      executed: '已执行',
      cancelled: '已取消',
      escalated: '已升级',
    }
    return texts[status] || status
  }

  const handleViewDetail = async (order: any) => {
    setSelectedOrder(order)
    try {
      const response = await approvalApi.getByOrder(order.id)
      setApprovals(response.data)
    } catch (error) {
      console.error('Failed to load approvals:', error)
    }
    setDetailVisible(true)
  }

  const handleExecute = async (order: any) => {
    try {
      await orderApi.execute(order.id)
      message.success('订单执行成功')
      loadOrders()
    } catch (error: any) {
      message.error(error.response?.data?.detail || '执行失败')
    }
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
      title: '类型',
      dataIndex: 'order_type',
      key: 'order_type',
      width: 80,
      render: (type: string) => (type === 'market' ? '市价' : '限价'),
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
      title: '价格',
      dataIndex: 'price',
      key: 'price',
      width: 100,
      align: 'right' as const,
      render: (val: number) => val?.toFixed(4),
    },
    {
      title: '总金额',
      dataIndex: 'total_amount',
      key: 'total_amount',
      width: 130,
      align: 'right' as const,
      render: (val: number) => `$${val?.toLocaleString()}`,
    },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      width: 100,
      render: (status: string) => (
        <Tag color={getStatusColor(status)}>{getStatusText(status)}</Tag>
      ),
    },
    {
      title: '大额订单',
      dataIndex: 'is_large_order',
      key: 'is_large_order',
      width: 100,
      render: (isLarge: boolean) => (isLarge ? <Tag color="red">是</Tag> : '否'),
    },
    {
      title: '创建时间',
      dataIndex: 'created_at',
      key: 'created_at',
      width: 170,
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
            icon={<EyeOutlined />}
            onClick={() => handleViewDetail(record)}
          >
            详情
          </Button>
          {(record.status === 'approved' || record.status === 'pending_approval') &&
            user?.role === 'trader' && (
              <Button
                type="link"
                size="small"
                icon={<PlayCircleOutlined />}
                onClick={() => handleExecute(record)}
              >
                执行
              </Button>
            )}
        </Space>
      ),
    },
  ]

  return (
    <div>
      <Card style={{ marginBottom: 16 }}>
        <Space>
          <span>状态筛选：</span>
          <Select
            defaultValue=""
            style={{ width: 150 }}
            onChange={setStatus}
            allowClear
          >
            <Option value="">全部状态</Option>
            <Option value="pending_approval">待审批</Option>
            <Option value="approved">已通过</Option>
            <Option value="executed">已执行</Option>
            <Option value="rejected">已拒绝</Option>
            <Option value="escalated">已升级</Option>
          </Select>
        </Space>
      </Card>

      <Card>
        <Table
          columns={columns}
          dataSource={orders}
          rowKey="id"
          loading={loading}
          pagination={{
            pageSize: 20,
            showSizeChanger: true,
            showTotal: (total) => `共 ${total} 条`,
          }}
        />
      </Card>

      <Modal
        title="订单详情"
        open={detailVisible}
        onCancel={() => setDetailVisible(false)}
        footer={null}
        width={600}
      >
        {selectedOrder && (
          <>
            <Descriptions column={2} bordered size="small" style={{ marginBottom: 16 }}>
              <Descriptions.Item label="订单号">
                <code>{selectedOrder.order_no}</code>
              </Descriptions.Item>
              <Descriptions.Item label="状态">
                <Tag color={getStatusColor(selectedOrder.status)}>
                  {getStatusText(selectedOrder.status)}
                </Tag>
              </Descriptions.Item>
              <Descriptions.Item label="标的">
                {selectedOrder.symbol} ({selectedOrder.symbol_name})
              </Descriptions.Item>
              <Descriptions.Item label="方向">
                <Tag color={selectedOrder.side === 'buy' ? 'green' : 'red'}>
                  {selectedOrder.side === 'buy' ? '买入' : '卖出'}
                </Tag>
              </Descriptions.Item>
              <Descriptions.Item label="数量">
                {selectedOrder.quantity?.toLocaleString()}
              </Descriptions.Item>
              <Descriptions.Item label="价格">
                {selectedOrder.price?.toFixed(4)}
              </Descriptions.Item>
              <Descriptions.Item label="总金额" span={2}>
                ${selectedOrder.total_amount?.toLocaleString()}
              </Descriptions.Item>
              <Descriptions.Item label="创建时间" span={2}>
                {new Date(selectedOrder.created_at).toLocaleString('zh-CN')}
              </Descriptions.Item>
            </Descriptions>

            <h4>审批流程</h4>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
              {approvals.map((appr: any, index: number) => (
                <div
                  key={appr.id}
                  style={{
                    padding: '12px 16px',
                    background: '#fafafa',
                    borderRadius: 4,
                    position: 'relative',
                  }}
                >
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <strong>
                      {appr.level === 'dept_head'
                        ? '部门主管审批'
                        : appr.level === 'risk_committee'
                        ? '风控委员会审批'
                        : '首席风险官审批'}
                    </strong>
                    <span>
                      {appr.is_approved ? (
                        <Tag color="green">已通过</Tag>
                      ) : appr.is_rejected ? (
                        <Tag color="red">已拒绝</Tag>
                      ) : appr.is_escalated ? (
                        <Tag color="orange">已超时升级</Tag>
                      ) : (
                        <Tag color="blue">待审批</Tag>
                      )}
                    </span>
                  </div>
                  {appr.comment && <div style={{ marginTop: 8, color: '#666' }}>意见：{appr.comment}</div>}
                  {appr.approved_at && (
                    <div style={{ marginTop: 4, fontSize: 12, color: '#999' }}>
                      审批时间：{new Date(appr.approved_at).toLocaleString('zh-CN')}
                    </div>
                  )}
                  {appr.deadline && !appr.is_approved && !appr.is_rejected && (
                    <div style={{ marginTop: 4, fontSize: 12, color: '#faad14' }}>
                      截止时间：{new Date(appr.deadline).toLocaleString('zh-CN')}
                    </div>
                  )}
                </div>
              ))}
            </div>
          </>
        )}
      </Modal>
    </div>
  )
}

export default OrderPage
