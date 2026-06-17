import React, { useEffect, useState } from 'react'
import {
  Card,
  List,
  Tag,
  Button,
  Tabs,
  Table,
  Badge,
  Space,
  Row,
  Col,
  Statistic,
  Progress,
  message,
} from 'antd'
import {
  ThunderboltOutlined,
  CalendarOutlined,
  BellOutlined,
  CheckCircleOutlined,
  ExclamationCircleOutlined,
  WarningOutlined,
  InfoCircleOutlined,
  RocketOutlined,
} from '@ant-design/icons'
import { eventApi, marketDataApi } from '../api/endpoints'
import { useAuthStore } from '../store/auth'
import ReactECharts from 'echarts-for-react'

const EventPage: React.FC = () => {
  const [events, setEvents] = useState<any[]>([])
  const [calendar, setCalendar] = useState<any[]>([])
  const [alerts, setAlerts] = useState<any[]>([])
  const [sentiment, setSentiment] = useState<any[]>([])
  const [unreadCount, setUnreadCount] = useState(0)
  const { user } = useAuthStore()

  useEffect(() => {
    loadEvents()
    loadCalendar()
    loadAlerts()
    loadSentiment()

    const interval = setInterval(() => {
      loadEvents()
      loadAlerts()
    }, 10000)

    return () => clearInterval(interval)
  }, [])

  const loadEvents = async () => {
    try {
      const response = await eventApi.getEvents(20)
      setEvents(response.data)
    } catch (error) {
      console.error('Failed to load events:', error)
    }
  }

  const loadCalendar = async () => {
    try {
      const response = await eventApi.getEconomicCalendar(7)
      setCalendar(response.data)
    } catch (error) {
      console.error('Failed to load calendar:', error)
    }
  }

  const loadAlerts = async () => {
    try {
      const response = await eventApi.getAlerts(true, 20)
      setAlerts(response.data)
      setUnreadCount(response.data.length)
    } catch (error) {
      console.error('Failed to load alerts:', error)
    }
  }

  const loadSentiment = async () => {
    try {
      const response = await eventApi.getSentiment()
      setSentiment(response.data)
    } catch (error) {
      console.error('Failed to load sentiment:', error)
    }
  }

  const handleGenerateEvent = async () => {
    try {
      await eventApi.generateEvent()
      message.success('事件已生成')
      loadEvents()
      loadAlerts()
    } catch (error) {
      console.error('Failed to generate event:', error)
    }
  }

  const handleMarkAllRead = async () => {
    try {
      await eventApi.markAllRead()
      message.success('全部已读')
      setUnreadCount(0)
      loadAlerts()
    } catch (error) {
      console.error('Failed to mark all read:', error)
    }
  }

  const getSeverityColor = (severity: string) => {
    const colors: Record<string, string> = {
      low: 'blue',
      medium: 'gold',
      high: 'orange',
      critical: 'red',
    }
    return colors[severity] || 'default'
  }

  const getSeverityText = (severity: string) => {
    const texts: Record<string, string> = {
      low: '低',
      medium: '中',
      high: '高',
      critical: '严重',
    }
    return texts[severity] || severity
  }

  const getSeverityIcon = (severity: string) => {
    switch (severity) {
      case 'critical':
        return <ThunderboltOutlined style={{ color: '#ff4d4f' }} />
      case 'high':
        return <WarningOutlined style={{ color: '#fa8c16' }} />
      case 'medium':
        return <InfoCircleOutlined style={{ color: '#faad14' }} />
      default:
        return <InfoCircleOutlined style={{ color: '#1890ff' }} />
    }
  }

  const getSentimentChart = () => {
    const marketTypes = ['股票', '外汇', '加密货币', '期货']
    const fearGreedData = sentiment.map((s: any) => s.fear_greed_index)
    const sentimentScores = sentiment.map((s: any) => s.sentiment_score)

    return {
      tooltip: {
        trigger: 'axis',
      },
      legend: {
        data: ['恐慌贪婪指数', '情绪得分'],
      },
      radar: {
        indicator: marketTypes.map((name) => ({ name, max: 100 })),
      },
      series: [
        {
          type: 'radar',
          data: [
            {
              value: fearGreedData,
              name: '恐慌贪婪指数',
              areaStyle: { opacity: 0.3 },
            },
            {
              value: sentimentScores,
              name: '情绪得分',
              areaStyle: { opacity: 0.3 },
            },
          ],
        },
      ],
    }
  }

  const eventColumns = [
    {
      title: '标题',
      dataIndex: 'title',
      key: 'title',
      render: (text: string, record: any) => (
        <Space>
          {getSeverityIcon(record.severity)}
          <span>{text}</span>
        </Space>
      ),
    },
    {
      title: '类型',
      dataIndex: 'event_type',
      key: 'event_type',
      width: 100,
    },
    {
      title: '严重程度',
      dataIndex: 'severity',
      key: 'severity',
      width: 100,
      render: (severity: string) => (
        <Tag color={getSeverityColor(severity)}>{getSeverityText(severity)}</Tag>
      ),
    },
    {
      title: '来源',
      dataIndex: 'source',
      key: 'source',
      width: 120,
    },
    {
      title: '影响分数',
      dataIndex: 'impact_score',
      key: 'impact_score',
      width: 100,
      render: (score: number) => (
        <Progress
          percent={Math.round(score * 100)}
          size="small"
          showInfo={false}
          strokeColor={score > 0.5 ? '#ff4d4f' : score > 0.3 ? '#faad14' : '#52c41a'}
        />
      ),
    },
    {
      title: '时间',
      dataIndex: 'created_at',
      key: 'created_at',
      width: 170,
      render: (time: string) => new Date(time).toLocaleString('zh-CN'),
    },
  ]

  const calendarColumns = [
    {
      title: '事件',
      dataIndex: 'title',
      key: 'title',
    },
    {
      title: '国家',
      dataIndex: 'country',
      key: 'country',
      width: 80,
    },
    {
      title: '指标',
      dataIndex: 'indicator',
      key: 'indicator',
      width: 150,
    },
    {
      title: '前值',
      dataIndex: 'previous',
      key: 'previous',
      width: 100,
    },
    {
      title: '预期',
      dataIndex: 'forecast',
      key: 'forecast',
      width: 100,
    },
    {
      title: '实际',
      dataIndex: 'actual',
      key: 'actual',
      width: 100,
    },
    {
      title: '影响',
      dataIndex: 'impact',
      key: 'impact',
      width: 80,
      render: (impact: string) => (
        <Tag color={getSeverityColor(impact)}>{getSeverityText(impact)}</Tag>
      ),
    },
    {
      title: '发布时间',
      dataIndex: 'release_time',
      key: 'release_time',
      width: 170,
      render: (time: string) => new Date(time).toLocaleString('zh-CN'),
    },
  ]

  const tabItems = [
    {
      key: 'events',
      label: (
        <Space>
          <ThunderboltOutlined />
          市场事件
        </Space>
      ),
      children: (
        <div>
          <div style={{ marginBottom: 16, textAlign: 'right' }}>
            <Button type="primary" icon={<RocketOutlined />} onClick={handleGenerateEvent}>
              模拟事件
            </Button>
          </div>
          <Table
            columns={eventColumns}
            dataSource={events}
            rowKey="id"
            pagination={{ pageSize: 10 }}
          />
        </div>
      ),
    },
    {
      key: 'calendar',
      label: (
        <Space>
          <CalendarOutlined />
          经济日历
        </Space>
      ),
      children: (
        <Table
          columns={calendarColumns}
          dataSource={calendar}
          rowKey="id"
          pagination={{ pageSize: 10 }}
        />
      ),
    },
    {
      key: 'alerts',
      label: (
        <Space>
          <BellOutlined />
          预警通知
          <Badge count={unreadCount} size="small" />
        </Space>
      ),
      children: (
        <div>
          <div style={{ marginBottom: 16, textAlign: 'right' }}>
            <Button icon={<CheckCircleOutlined />} onClick={handleMarkAllRead}>
              全部已读
            </Button>
          </div>
          <List
            dataSource={alerts}
            renderItem={(item: any) => (
              <List.Item key={item.id} style={{ padding: '12px 16px', background: '#fafafa', borderRadius: 4, marginBottom: 8 }}>
                <List.Item.Meta
                  avatar={<div style={{ fontSize: 24 }}>{getSeverityIcon(item.severity)}</div>}
                  title={
                    <Space>
                      <Tag color={getSeverityColor(item.severity)}>{item.alert_type}</Tag>
                      <strong>{item.title}</strong>
                    </Space>
                  }
                  description={
                    <div>
                      <p style={{ margin: '4px 0', color: '#666' }}>{item.message}</p>
                      <span style={{ fontSize: 12, color: '#999' }}>
                        {new Date(item.created_at).toLocaleString('zh-CN')}
                      </span>
                    </div>
                  }
                />
                {!item.is_read && <Badge status="processing" />}
              </List.Item>
            )}
          />
        </div>
      ),
    },
    {
      key: 'sentiment',
      label: (
        <Space>
          <ExclamationCircleOutlined />
          市场情绪
        </Space>
      ),
      children: (
        <Row gutter={16}>
          <Col span={12}>
            <Card title="情绪雷达图">
              <ReactECharts option={getSentimentChart()} style={{ height: 350 }} />
            </Card>
          </Col>
          <Col span={12}>
            <Card title="情绪指标详情">
              {sentiment.map((s: any) => (
                <Card key={s.id} size="small" style={{ marginBottom: 8 }}>
                  <Row gutter={16}>
                    <Col span={8}>
                      <Statistic
                        title={s.market_type === 'stock' ? '股票' : s.market_type === 'forex' ? '外汇' : s.market_type === 'crypto' ? '加密货币' : '期货'}
                        value={s.fear_greed_index?.toFixed(1)}
                        valueStyle={{
                          color:
                            s.fear_greed_index > 70
                              ? '#52c41a'
                              : s.fear_greed_index > 30
                              ? '#faad14'
                              : '#ff4d4f',
                        }}
                      />
                      <div style={{ fontSize: 12, color: '#999' }}>
                        {s.fear_greed_index > 70
                          ? '贪婪'
                          : s.fear_greed_index > 30
                          ? '中性'
                          : '恐慌'}
                      </div>
                    </Col>
                    <Col span={8}>
                      <div style={{ fontSize: 12, color: '#999', marginBottom: 4 }}>VIX</div>
                      <div style={{ fontSize: 18, fontWeight: 'bold' }}>{s.vix?.toFixed(2)}</div>
                    </Col>
                    <Col span={8}>
                      <div style={{ fontSize: 12, color: '#999', marginBottom: 4 }}>看跌看涨比</div>
                      <div style={{ fontSize: 18, fontWeight: 'bold' }}>{s.put_call_ratio?.toFixed(2)}</div>
                    </Col>
                  </Row>
                </Card>
              ))}
            </Card>
          </Col>
        </Row>
      ),
    },
  ]

  return (
    <div>
      <Card>
        <Tabs defaultActiveKey="events" items={tabItems} />
      </Card>
    </div>
  )
}

export default EventPage
