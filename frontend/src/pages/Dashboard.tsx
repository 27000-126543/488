import React, { useEffect, useState, useRef } from 'react'
import { Row, Col, Card, Statistic, Table, Tag, Space, Button, Select } from 'antd'
import {
  RiseOutlined,
  FallOutlined,
  SwapOutlined,
  SafetyCertificateOutlined,
  DollarOutlined,
  ExclamationCircleOutlined,
  DownloadOutlined,
} from '@ant-design/icons'
import ReactECharts from 'echarts-for-react'
import { useDashboardStore } from '../store/dashboard'
import { useAuthStore } from '../store/auth'
import { dashboardApi, marketDataApi } from '../api/endpoints'

const { Option } = Select

const DashboardPage: React.FC = () => {
  const { stats, riskHeatmap, tradeFrequency, pendingQueue } = useDashboardStore()
  const { fetchStats, fetchRiskHeatmap, fetchTradeFrequency, fetchPendingQueue } = useDashboardStore()
  const { user } = useAuthStore()
  const [marketType, setMarketType] = useState<string>('')
  const [marketData, setMarketData] = useState<any[]>([])
  const wsRef = useRef<WebSocket | null>(null)

  useEffect(() => {
    fetchStats()
    fetchRiskHeatmap()
    fetchTradeFrequency()
    fetchPendingQueue()
    loadMarketData()

    const ws = new WebSocket(`ws://${window.location.host}/ws/market`)
    ws.onmessage = (event) => {
      const data = JSON.parse(event.data)
      if (data.type === 'market_data') {
        setMarketData(data.data)
      }
    }
    wsRef.current = ws

    const interval = setInterval(() => {
      fetchStats()
      fetchPendingQueue()
    }, 5000)

    return () => {
      clearInterval(interval)
      if (wsRef.current) {
        wsRef.current.close()
      }
    }
  }, [])

  const loadMarketData = async () => {
    try {
      const response = await marketDataApi.list(marketType || undefined)
      setMarketData(response.data)
    } catch (error) {
      console.error('Failed to load market data:', error)
    }
  }

  useEffect(() => {
    loadMarketData()
  }, [marketType])

  const handleExport = async () => {
    try {
      const response = await dashboardApi.exportSummary()
      console.log('Export summary:', response.data)
      // 可以在这里实现下载功能
    } catch (error) {
      console.error('Export failed:', error)
    }
  }

  const getRiskColor = (level: string) => {
    const colors: Record<string, string> = {
      normal: 'green',
      medium: 'gold',
      high: 'orange',
      critical: 'red',
    }
    return colors[level] || 'default'
  }

  const getRiskText = (level: string) => {
    const texts: Record<string, string> = {
      normal: '正常',
      medium: '中等',
      high: '较高',
      critical: '危险',
    }
    return texts[level] || level
  }

  const getValueChartOption = () => {
    const data = tradeFrequency.map((item: any) => item.date)
    const buyData = tradeFrequency.map((item: any) => item.buy)
    const sellData = tradeFrequency.map((item: any) => item.sell)

    return {
      tooltip: {
        trigger: 'axis',
      },
      legend: {
        data: ['买入', '卖出'],
      },
      grid: {
        left: '3%',
        right: '4%',
        bottom: '3%',
        containLabel: true,
      },
      xAxis: {
        type: 'category',
        data: data,
        axisLabel: {
          rotate: 45,
          fontSize: 10,
        },
      },
      yAxis: {
        type: 'value',
      },
      series: [
        {
          name: '买入',
          type: 'bar',
          stack: 'total',
          data: buyData,
          itemStyle: { color: '#52c41a' },
        },
        {
          name: '卖出',
          type: 'bar',
          stack: 'total',
          data: sellData,
          itemStyle: { color: '#ff4d4f' },
        },
      ],
    }
  }

  const getHeatmapOption = () => {
    const positions: any[] = []
    riskHeatmap.forEach((portfolio: any) => {
      portfolio.positions?.forEach((pos: any) => {
        positions.push([
          pos.symbol,
          portfolio.portfolio_name,
          pos.risk_score || 0,
          pos.market_value,
        ])
      })
    })

    const xData = Array.from(new Set(positions.map(p => p[0])))
    const yData = riskHeatmap.map(p => p.portfolio_name)

    return {
      tooltip: {
        position: 'top',
        formatter: (params: any) => {
          return `${params.data[1]} - ${params.data[0]}<br/>风险评分: ${params.data[2]}<br/>市值: $${params.data[3]?.toLocaleString()}`
        },
      },
      grid: {
        height: '60%',
        top: '10%',
      },
      xAxis: {
        type: 'category',
        data: xData,
        splitArea: { show: true },
        axisLabel: { rotate: 45, fontSize: 10 },
      },
      yAxis: {
        type: 'category',
        data: yData,
        splitArea: { show: true },
      },
      visualMap: {
        min: 0,
        max: 100,
        calculable: true,
        orient: 'horizontal',
        left: 'center',
        bottom: '5%',
        inRange: {
          color: ['#52c41a', '#faad14', '#ff4d4f'],
        },
      },
      series: [
        {
          name: '风险评分',
          type: 'heatmap',
          data: positions,
          label: {
            show: false,
          },
          emphasis: {
            itemStyle: {
              shadowBlur: 10,
              shadowColor: 'rgba(0, 0, 0, 0.5)',
            },
          },
        },
      ],
    }
  }

  const marketColumns = [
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
      ellipsis: true,
    },
    {
      title: '最新价',
      dataIndex: 'price',
      key: 'price',
      width: 100,
      align: 'right' as const,
      render: (val: number) => val?.toLocaleString(undefined, { maximumFractionDigits: 4 }),
    },
    {
      title: '涨跌幅',
      dataIndex: 'change_pct',
      key: 'change_pct',
      width: 100,
      align: 'right' as const,
      render: (val: number) => (
        <span style={{ color: val >= 0 ? '#52c41a' : '#ff4d4f' }}>
          {val >= 0 ? '+' : ''}{val?.toFixed(2)}%
        </span>
      ),
    },
  ]

  const pendingColumns = [
    {
      title: '订单号',
      dataIndex: 'order_no',
      key: 'order_no',
      width: 180,
    },
    {
      title: '标的',
      dataIndex: 'symbol_name',
      key: 'symbol_name',
      width: 120,
    },
    {
      title: '方向',
      dataIndex: 'side',
      key: 'side',
      width: 60,
      render: (side: string) => (
        <Tag color={side === 'buy' ? 'green' : 'red'}>
          {side === 'buy' ? '买入' : '卖出'}
        </Tag>
      ),
    },
    {
      title: '金额',
      dataIndex: 'total_amount',
      key: 'total_amount',
      width: 120,
      align: 'right' as const,
      render: (val: number) => `$${val?.toLocaleString()}`,
    },
    {
      title: '当前审批',
      dataIndex: 'current_level',
      key: 'current_level',
      width: 120,
      render: (level: string) => {
        const levelMap: Record<string, string> = {
          dept_head: '部门主管',
          risk_committee: '风控委员会',
          cro: '首席风险官',
        }
        return <Tag color="blue">{levelMap[level] || level}</Tag>
      },
    },
    {
      title: '交易员',
      dataIndex: 'trader',
      key: 'trader',
      width: 100,
    },
  ]

  return (
    <div>
      <Row gutter={[16, 16]}>
        <Col span={6}>
          <Card>
            <Statistic
              title="总资产净值"
              value={stats.total_assets || 0}
              precision={2}
              prefix={<DollarOutlined />}
              valueStyle={{ color: '#1890ff' }}
            />
          </Card>
        </Col>
        <Col span={6}>
          <Card>
            <Statistic
              title="今日盈亏"
              value={stats.daily_pnl || 0}
              precision={2}
              prefix={stats.daily_pnl >= 0 ? <RiseOutlined /> : <FallOutlined />}
              valueStyle={{ color: stats.daily_pnl >= 0 ? '#52c41a' : '#ff4d4f' }}
              suffix={`(${stats.daily_pnl_pct?.toFixed(2)}%)`}
            />
          </Card>
        </Col>
        <Col span={6}>
          <Card>
            <Statistic
              title="今日交易笔数"
              value={stats.today_trades || 0}
              prefix={<SwapOutlined />}
              valueStyle={{ color: '#722ed1' }}
            />
          </Card>
        </Col>
        <Col span={6}>
          <Card>
            <Statistic
              title="风险等级"
              value={getRiskText(stats.risk_level)}
              prefix={<SafetyCertificateOutlined />}
              valueStyle={{ color: getRiskColor(stats.risk_level) === 'green' ? '#52c41a' : getRiskColor(stats.risk_level) === 'red' ? '#ff4d4f' : '#faad14' }}
            />
            <div style={{ marginTop: 8 }}>
              <Tag color={getRiskColor(stats.risk_level)}>
                VaR 95%: ${stats.var_95?.toLocaleString()}
              </Tag>
            </div>
          </Card>
        </Col>
      </Row>

      <Row gutter={[16, 16]} style={{ marginTop: 16 }}>
        <Col span={16}>
          <Card
            title="交易频次"
            extra={
              <Space>
                <Select defaultValue="30d" style={{ width: 100 }} size="small">
                  <Option value="7d">近7天</Option>
                  <Option value="30d">近30天</Option>
                  <Option value="90d">近90天</Option>
                </Select>
              </Space>
            }
          >
            <ReactECharts option={getValueChartOption()} style={{ height: 280 }} />
          </Card>
        </Col>
        <Col span={8}>
          <Card
            title="待审批队列"
            extra={<a onClick={() => window.location.href = '/approvals'}>查看全部</a>}
          >
            <Table
              columns={pendingColumns}
              dataSource={pendingQueue}
              size="small"
              pagination={false}
              scroll={{ y: 240 }}
              rowKey="order_id"
            />
          </Card>
        </Col>
      </Row>

      <Row gutter={[16, 16]} style={{ marginTop: 16 }}>
        <Col span={16}>
          <Card
            title="风险热力图"
            extra={
              <Button
                type="primary"
                icon={<DownloadOutlined />}
                size="small"
                onClick={handleExport}
              >
                导出月报
              </Button>
            }
          >
            <ReactECharts option={getHeatmapOption()} style={{ height: 320 }} />
          </Card>
        </Col>
        <Col span={8}>
          <Card
            title="实时行情"
            extra={
              <Select
                defaultValue=""
                style={{ width: 120 }}
                size="small"
                onChange={setMarketType}
              >
                <Option value="">全部</Option>
                <Option value="stock">股票</Option>
                <Option value="forex">外汇</Option>
                <Option value="crypto">加密货币</Option>
                <Option value="futures">期货</Option>
              </Select>
            }
          >
            <Table
              columns={marketColumns}
              dataSource={marketData}
              size="small"
              pagination={false}
              scroll={{ y: 280 }}
              rowKey="symbol"
            />
          </Card>
        </Col>
      </Row>

      {pendingQueue.length > 0 && (
        <div
          style={{
            position: 'fixed',
            top: 80,
            right: 20,
            zIndex: 1000,
          }}
        >
          <Card size="small" style={{ boxShadow: '0 4px 12px rgba(0,0,0,0.15)' }}>
            <Space>
              <ExclamationCircleOutlined style={{ color: '#faad14', fontSize: 20 }} />
              <span>有 {pendingQueue.length} 笔订单待审批</span>
            </Space>
          </Card>
        </div>
      )}
    </div>
  )
}

export default DashboardPage
