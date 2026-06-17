import React, { useEffect, useState } from 'react'
import {
  Card,
  Table,
  Button,
  Modal,
  Form,
  Input,
  Select,
  Tag,
  Statistic,
  Row,
  Col,
  Space,
  message,
  Popconfirm,
} from 'antd'
import {
  PlusOutlined,
  EyeOutlined,
  RiseOutlined,
  FallOutlined,
  DeleteOutlined,
} from '@ant-design/icons'
import { portfolioApi, orderApi, recommendationApi } from '../api/endpoints'
import { useAuthStore } from '../store/auth'
import ReactECharts from 'echarts-for-react'

const { Option } = Select

const PortfolioPage: React.FC = () => {
  const [portfolios, setPortfolios] = useState<any[]>([])
  const [loading, setLoading] = useState(false)
  const [selectedPortfolio, setSelectedPortfolio] = useState<any>(null)
  const [isCreateModalVisible, setIsCreateModalVisible] = useState(false)
  const [isOrderModalVisible, setIsOrderModalVisible] = useState(false)
  const [recommendations, setRecommendations] = useState<any[]>([])
  const [positions, setPositions] = useState<any[]>([])
  const { user } = useAuthStore()
  const [form] = Form.useForm()
  const [orderForm] = Form.useForm()

  useEffect(() => {
    loadPortfolios()
  }, [])

  const loadPortfolios = async () => {
    setLoading(true)
    try {
      const response = await portfolioApi.list()
      setPortfolios(response.data)
      if (response.data.length > 0 && !selectedPortfolio) {
        setSelectedPortfolio(response.data[0])
        loadPositions(response.data[0])
        loadRecommendations(response.data[0].id)
      }
    } catch (error) {
      console.error('Failed to load portfolios:', error)
    } finally {
      setLoading(false)
    }
  }

  const loadPositions = (portfolio: any) => {
    setPositions(portfolio.positions || [])
  }

  const loadRecommendations = async (portfolioId: number) => {
    try {
      const response = await recommendationApi.getRecommendations(portfolioId)
      setRecommendations(response.data)
    } catch (error) {
      console.error('Failed to load recommendations:', error)
    }
  }

  const handleCreatePortfolio = async (values: any) => {
    try {
      await portfolioApi.create(values)
      message.success('创建成功')
      setIsCreateModalVisible(false)
      form.resetFields()
      loadPortfolios()
    } catch (error: any) {
      message.error(error.response?.data?.detail || '创建失败')
    }
  }

  const handleCreateOrder = async (values: any) => {
    try {
      const orderData = {
        portfolio_id: selectedPortfolio.id,
        symbol: values.symbol,
        side: values.side,
        order_type: 'market',
        quantity: values.quantity,
      }
      await orderApi.create(orderData)
      message.success('订单创建成功')
      setIsOrderModalVisible(false)
      orderForm.resetFields()
      loadPortfolios()
    } catch (error: any) {
      message.error(error.response?.data?.detail || '创建失败')
    }
  }

  const handleSelectPortfolio = (portfolio: any) => {
    setSelectedPortfolio(portfolio)
    loadPositions(portfolio)
    loadRecommendations(portfolio.id)
  }

  const getAllocationChart = () => {
    const data = positions.map((p: any) => ({
      value: p.market_value,
      name: p.symbol,
    }))

    return {
      tooltip: {
        trigger: 'item',
        formatter: '{b}: ${c} ({d}%)',
      },
      legend: {
        orient: 'vertical',
        right: 10,
        top: 'center',
      },
      series: [
        {
          type: 'pie',
          radius: ['40%', '70%'],
          avoidLabelOverlap: false,
          itemStyle: {
            borderRadius: 10,
            borderColor: '#fff',
            borderWidth: 2,
          },
          label: {
            show: false,
            position: 'center',
          },
          emphasis: {
            label: {
              show: true,
              fontSize: 20,
              fontWeight: 'bold',
            },
          },
          data: data,
        },
      ],
    }
  }

  const positionColumns = [
    {
      title: '代码',
      dataIndex: 'symbol',
      key: 'symbol',
      width: 100,
      render: (text: string) => <strong>{text}</strong>,
    },
    {
      title: '名称',
      dataIndex: 'symbol_name',
      key: 'symbol_name',
      width: 150,
    },
    {
      title: '市场类型',
      dataIndex: 'market_type',
      key: 'market_type',
      width: 100,
      render: (type: string) => {
        const typeMap: Record<string, { color: string; text: string }> = {
          stock: { color: 'blue', text: '股票' },
          forex: { color: 'green', text: '外汇' },
          crypto: { color: 'orange', text: '加密货币' },
          futures: { color: 'purple', text: '期货' },
        }
        const info = typeMap[type] || { color: 'default', text: type }
        return <Tag color={info.color}>{info.text}</Tag>
      },
    },
    {
      title: '持仓数量',
      dataIndex: 'quantity',
      key: 'quantity',
      width: 120,
      align: 'right' as const,
      render: (val: number) => val?.toLocaleString(),
    },
    {
      title: '成本价',
      dataIndex: 'avg_cost',
      key: 'avg_cost',
      width: 120,
      align: 'right' as const,
      render: (val: number) => val?.toFixed(4),
    },
    {
      title: '现价',
      dataIndex: 'current_price',
      key: 'current_price',
      width: 120,
      align: 'right' as const,
      render: (val: number) => val?.toFixed(4),
    },
    {
      title: '市值',
      dataIndex: 'market_value',
      key: 'market_value',
      width: 140,
      align: 'right' as const,
      render: (val: number) => `$${val?.toLocaleString(undefined, { maximumFractionDigits: 2 })}`,
    },
    {
      title: '权重',
      dataIndex: 'weight',
      key: 'weight',
      width: 100,
      align: 'right' as const,
      render: (val: number) => `${(val * 100)?.toFixed(2)}%`,
    },
    {
      title: '浮动盈亏',
      dataIndex: 'unrealized_pnl',
      key: 'unrealized_pnl',
      width: 140,
      align: 'right' as const,
      render: (val: number, record: any) => (
        <span style={{ color: val >= 0 ? '#52c41a' : '#ff4d4f' }}>
          {val >= 0 ? '+' : ''}${val?.toLocaleString(undefined, { maximumFractionDigits: 2 })}
          <div style={{ fontSize: 12 }}>
            ({record.unrealized_pnl_pct >= 0 ? '+' : ''}{record.unrealized_pnl_pct?.toFixed(2)}%)
          </div>
        </span>
      ),
    },
    {
      title: '波动率',
      dataIndex: 'volatility',
      key: 'volatility',
      width: 100,
      align: 'right' as const,
      render: (val: number) => `${val?.toFixed(2)}%`,
    },
  ]

  const recommendationColumns = [
    {
      title: '标的',
      dataIndex: 'symbol',
      key: 'symbol',
      width: 100,
    },
    {
      title: '建议',
      dataIndex: 'action',
      key: 'action',
      width: 80,
      render: (action: string, record: any) => (
        <Tag color={record.side === 'buy' ? 'green' : 'red'}>{action}</Tag>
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
      title: '目标价',
      dataIndex: 'target_price',
      key: 'target_price',
      width: 100,
      align: 'right' as const,
      render: (val: number) => val?.toFixed(4),
    },
    {
      title: '止损价',
      dataIndex: 'stop_loss',
      key: 'stop_loss',
      width: 100,
      align: 'right' as const,
      render: (val: number) => val?.toFixed(4),
    },
    {
      title: '置信度',
      dataIndex: 'confidence',
      key: 'confidence',
      width: 100,
      render: (val: number) => (
        <div style={{ width: '100%' }}>
          <div style={{ height: 6, background: '#f0f0f0', borderRadius: 3 }}>
            <div
              style={{
                width: `${val}%`,
                height: '100%',
                background: val > 70 ? '#52c41a' : val > 50 ? '#faad14' : '#ff4d4f',
                borderRadius: 3,
              }}
            />
          </div>
          <span style={{ fontSize: 12 }}>{val?.toFixed(0)}%</span>
        </div>
      ),
    },
    {
      title: '理由',
      dataIndex: 'reason',
      key: 'reason',
      ellipsis: true,
    },
    {
      title: '操作',
      key: 'action_col',
      width: 80,
      render: (_: any, record: any) => (
        <Button
          type="link"
          size="small"
          onClick={() => {
            orderForm.setFieldsValue({
              symbol: record.symbol,
              side: record.side,
              quantity: record.quantity,
            })
            setIsOrderModalVisible(true)
          }}
        >
          下单
        </Button>
      ),
    },
  ]

  return (
    <div>
      <Row gutter={[16, 16]}>
        <Col span={6}>
          <Card
            title="投资组合"
            extra={
              <Button
                type="primary"
                icon={<PlusOutlined />}
                size="small"
                onClick={() => setIsCreateModalVisible(true)}
              >
                新建
              </Button>
            }
            style={{ height: '100%' }}
          >
            {portfolios.map((p: any) => (
              <Card
                key={p.id}
                size="small"
                style={{
                  marginBottom: 8,
                  cursor: 'pointer',
                  border: selectedPortfolio?.id === p.id ? '2px solid #1890ff' : '1px solid #f0f0f0',
                }}
                onClick={() => handleSelectPortfolio(p)}
              >
                <div style={{ fontWeight: 'bold', marginBottom: 4 }}>{p.name}</div>
                <div style={{ color: '#666', fontSize: 12, marginBottom: 8 }}>
                  {p.description || '暂无描述'}
                </div>
                <Row gutter={8}>
                  <Col span={12}>
                    <div style={{ fontSize: 12, color: '#999' }}>总资产</div>
                    <div style={{ fontWeight: 'bold' }}>
                      ${p.total_value?.toLocaleString(undefined, { maximumFractionDigits: 0 })}
                    </div>
                  </Col>
                  <Col span={12}>
                    <div style={{ fontSize: 12, color: '#999' }}>总盈亏</div>
                    <div style={{ color: p.total_pnl >= 0 ? '#52c41a' : '#ff4d4f', fontWeight: 'bold' }}>
                      {p.total_pnl >= 0 ? '+' : ''}${p.total_pnl?.toLocaleString(undefined, { maximumFractionDigits: 0 })}
                    </div>
                  </Col>
                </Row>
              </Card>
            ))}
          </Card>
        </Col>

        <Col span={18}>
          {selectedPortfolio && (
            <>
              <Card style={{ marginBottom: 16 }}>
                <Row gutter={16}>
                  <Col span={6}>
                    <Statistic
                      title="组合总值"
                      value={selectedPortfolio.total_value}
                      precision={2}
                      prefix="$"
                      valueStyle={{ color: '#1890ff' }}
                    />
                  </Col>
                  <Col span={6}>
                    <Statistic
                      title="累计盈亏"
                      value={selectedPortfolio.total_pnl}
                      precision={2}
                      prefix={selectedPortfolio.total_pnl >= 0 ? <RiseOutlined /> : <FallOutlined />}
                      valueStyle={{ color: selectedPortfolio.total_pnl >= 0 ? '#52c41a' : '#ff4d4f' }}
                    />
                  </Col>
                  <Col span={6}>
                    <Statistic
                      title="持仓数量"
                      value={positions.length}
                      suffix="只"
                      valueStyle={{ color: '#722ed1' }}
                    />
                  </Col>
                  <Col span={6}>
                    <Space>
                      <Button type="primary" onClick={() => setIsOrderModalVisible(true)}>
                        下单交易
                      </Button>
                    </Space>
                  </Col>
                </Row>
              </Card>

              <Card title="持仓明细" style={{ marginBottom: 16 }}>
                <Table
                  columns={positionColumns}
                  dataSource={positions}
                  rowKey="id"
                  size="small"
                  pagination={false}
                  scroll={{ x: 1000 }}
                />
              </Card>

              <Row gutter={16}>
                <Col span={8}>
                  <Card title="资产配置">
                    <ReactECharts option={getAllocationChart()} style={{ height: 280 }} />
                  </Card>
                </Col>
                <Col span={16}>
                  <Card title="智能交易建议">
                    <Table
                      columns={recommendationColumns}
                      dataSource={recommendations}
                      rowKey="id"
                      size="small"
                      pagination={false}
                      scroll={{ y: 260 }}
                    />
                  </Card>
                </Col>
              </Row>
            </>
          )}
        </Col>
      </Row>

      <Modal
        title="新建投资组合"
        open={isCreateModalVisible}
        onCancel={() => setIsCreateModalVisible(false)}
        footer={null}
      >
        <Form form={form} layout="vertical" onFinish={handleCreatePortfolio}>
          <Form.Item
            label="组合名称"
            name="name"
            rules={[{ required: true, message: '请输入组合名称' }]}
          >
            <Input placeholder="请输入组合名称" />
          </Form.Item>
          <Form.Item label="描述" name="description">
            <Input.TextArea rows={3} placeholder="请输入组合描述" />
          </Form.Item>
          <Form.Item label="基准货币" name="base_currency" initialValue="USD">
            <Select>
              <Option value="USD">USD</Option>
              <Option value="CNY">CNY</Option>
              <Option value="EUR">EUR</Option>
            </Select>
          </Form.Item>
          <Form.Item style={{ textAlign: 'right', marginBottom: 0 }}>
            <Space>
              <Button onClick={() => setIsCreateModalVisible(false)}>取消</Button>
              <Button type="primary" htmlType="submit">
                创建
              </Button>
            </Space>
          </Form.Item>
        </Form>
      </Modal>

      <Modal
        title="创建订单"
        open={isOrderModalVisible}
        onCancel={() => setIsOrderModalVisible(false)}
        footer={null}
      >
        <Form form={orderForm} layout="vertical" onFinish={handleCreateOrder}>
          <Form.Item
            label="标的代码"
            name="symbol"
            rules={[{ required: true, message: '请输入标的代码' }]}
          >
            <Input placeholder="如: AAPL" />
          </Form.Item>
          <Form.Item
            label="交易方向"
            name="side"
            rules={[{ required: true, message: '请选择交易方向' }]}
          >
            <Select>
              <Option value="buy">买入</Option>
              <Option value="sell">卖出</Option>
            </Select>
          </Form.Item>
          <Form.Item
            label="数量"
            name="quantity"
            rules={[{ required: true, message: '请输入数量' }]}
          >
            <Input type="number" placeholder="请输入数量" />
          </Form.Item>
          <Form.Item style={{ textAlign: 'right', marginBottom: 0 }}>
            <Space>
              <Button onClick={() => setIsOrderModalVisible(false)}>取消</Button>
              <Button type="primary" htmlType="submit">
                提交
              </Button>
            </Space>
          </Form.Item>
        </Form>
      </Modal>
    </div>
  )
}

export default PortfolioPage
