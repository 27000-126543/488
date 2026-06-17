import React, { useEffect, useState } from 'react'
import { Card, Row, Col, Statistic, Table, Tag, Select, Progress, Alert, List, Button, Space } from 'antd'
import {
  WarningOutlined,
  SafetyOutlined,
  ThunderboltOutlined,
  ArrowUpOutlined,
  ArrowDownOutlined,
  ReloadOutlined,
} from '@ant-design/icons'
import ReactECharts from 'echarts-for-react'
import { riskApi, portfolioApi } from '../api/endpoints'
import { useAuthStore } from '../store/auth'

const { Option } = Select

const RiskPage: React.FC = () => {
  const [portfolios, setPortfolios] = useState<any[]>([])
  const [selectedPortfolio, setSelectedPortfolio] = useState<number | null>(null)
  const [riskMetrics, setRiskMetrics] = useState<any>(null)
  const [alerts, setAlerts] = useState<string[]>([])
  const [hedgeSuggestions, setHedgeSuggestions] = useState<any[]>([])
  const [riskHistory, setRiskHistory] = useState<any[]>([])
  const [loading, setLoading] = useState(false)
  const { user } = useAuthStore()

  useEffect(() => {
    loadPortfolios()
  }, [])

  useEffect(() => {
    if (selectedPortfolio) {
      loadRiskData(selectedPortfolio)
    }
  }, [selectedPortfolio])

  const loadPortfolios = async () => {
    try {
      const response = await portfolioApi.list()
      setPortfolios(response.data)
      if (response.data.length > 0) {
        setSelectedPortfolio(response.data[0].id)
      }
    } catch (error) {
      console.error('Failed to load portfolios:', error)
    }
  }

  const loadRiskData = async (portfolioId: number) => {
    setLoading(true)
    try {
      const [metricsRes, alertsRes, hedgeRes, historyRes] = await Promise.all([
        riskApi.getPortfolioRisk(portfolioId),
        riskApi.getAlerts(portfolioId),
        riskApi.getHedgeSuggestions(portfolioId),
        riskApi.getHistory(portfolioId),
      ])

      setRiskMetrics(metricsRes.data)
      setAlerts(alertsRes.data.alerts || [])
      setHedgeSuggestions(hedgeRes.data.suggestions || [])
      setRiskHistory(historyRes.data || [])
    } catch (error) {
      console.error('Failed to load risk data:', error)
    } finally {
      setLoading(false)
    }
  }

  const handleRefresh = () => {
    if (selectedPortfolio) {
      riskApi.refreshRisk(selectedPortfolio).then(() => {
        loadRiskData(selectedPortfolio)
      })
    }
  }

  const getRiskLevelColor = (level: string) => {
    const colors: Record<string, string> = {
      normal: '#52c41a',
      medium: '#faad14',
      high: '#fa8c16',
      critical: '#ff4d4f',
    }
    return colors[level] || '#999'
  }

  const getRiskLevelText = (level: string) => {
    const texts: Record<string, string> = {
      normal: '正常',
      medium: '中等',
      high: '较高',
      critical: '危险',
    }
    return texts[level] || level
  }

  const getVarChartOption = () => {
    const data = riskHistory.slice(-30)
    return {
      tooltip: {
        trigger: 'axis',
      },
      legend: {
        data: ['VaR 95%', '波动率'],
      },
      grid: {
        left: '3%',
        right: '4%',
        bottom: '3%',
        containLabel: true,
      },
      xAxis: {
        type: 'category',
        data: data.map((d: any) => new Date(d.timestamp).toLocaleDateString()),
        axisLabel: { rotate: 45, fontSize: 10 },
      },
      yAxis: [
        {
          type: 'value',
          name: 'VaR ($)',
          position: 'left',
        },
        {
          type: 'value',
          name: '波动率 (%)',
          position: 'right',
        },
      ],
      series: [
        {
          name: 'VaR 95%',
          type: 'line',
          yAxisIndex: 0,
          data: data.map((d: any) => d.var_95),
          areaStyle: { opacity: 0.3 },
          itemStyle: { color: '#ff4d4f' },
        },
        {
          name: '波动率',
          type: 'line',
          yAxisIndex: 1,
          data: data.map((d: any) => d.volatility),
          itemStyle: { color: '#1890ff' },
        },
      ],
    }
  }

  const greekColumns = [
    {
      title: '希腊字母',
      dataIndex: 'name',
      key: 'name',
      width: 100,
    },
    {
      title: '数值',
      dataIndex: 'value',
      key: 'value',
      width: 120,
      align: 'right' as const,
    },
    {
      title: '含义',
      dataIndex: 'meaning',
      key: 'meaning',
    },
  ]

  const greekData = riskMetrics
    ? [
        { name: 'Delta', value: riskMetrics.delta?.toFixed(4), meaning: '价格变动敏感度' },
        { name: 'Gamma', value: riskMetrics.gamma?.toFixed(4), meaning: 'Delta的变动率' },
        { name: 'Theta', value: riskMetrics.theta?.toFixed(4), meaning: '时间衰减' },
        { name: 'Vega', value: riskMetrics.vega?.toFixed(4), meaning: '波动率敏感度' },
        { name: 'Rho', value: riskMetrics.rho?.toFixed(4), meaning: '利率敏感度' },
      ]
    : []

  return (
    <div>
      <Card style={{ marginBottom: 16 }}>
        <Space>
          <span>选择组合：</span>
          <Select
            style={{ width: 250 }}
            value={selectedPortfolio}
            onChange={setSelectedPortfolio}
          >
            {portfolios.map((p: any) => (
              <Option key={p.id} value={p.id}>
                {p.name}
              </Option>
            ))}
          </Select>
          <Button icon={<ReloadOutlined />} onClick={handleRefresh}>
            刷新
          </Button>
        </Space>
      </Card>

      {alerts.length > 0 && (
        <div style={{ marginBottom: 16 }}>
          {alerts.map((alert, index) => (
            <Alert
              key={index}
              message={alert}
              type="warning"
              showIcon
              icon={<WarningOutlined />}
              style={{ marginBottom: 8 }}
            />
          ))}
        </div>
      )}

      <Row gutter={[16, 16]}>
        <Col span={6}>
          <Card>
            <Statistic
              title="风险等级"
              value={riskMetrics ? getRiskLevelText(riskMetrics.risk_level) : '-'}
              valueStyle={{ color: getRiskLevelColor(riskMetrics?.risk_level) }}
              prefix={<SafetyOutlined />}
            />
            {riskMetrics?.var_breached && (
              <Tag color="red" icon={<WarningOutlined />}>
                VaR已突破
              </Tag>
            )}
          </Card>
        </Col>
        <Col span={6}>
          <Card>
            <Statistic
              title="VaR 95%"
              value={riskMetrics?.var_95 || 0}
              precision={2}
              prefix="$"
              valueStyle={{ color: '#ff4d4f' }}
            />
            <div style={{ marginTop: 4, color: '#999', fontSize: 12 }}>
              占净值: {riskMetrics?.var_pct?.toFixed(2)}%
            </div>
          </Card>
        </Col>
        <Col span={6}>
          <Card>
            <Statistic
              title="VaR 99%"
              value={riskMetrics?.var_99 || 0}
              precision={2}
              prefix="$"
              valueStyle={{ color: '#fa8c16' }}
            />
          </Card>
        </Col>
        <Col span={6}>
          <Card>
            <Statistic
              title="预期损失 (ES)"
              value={riskMetrics?.expected_shortfall || 0}
              precision={2}
              prefix="$"
              valueStyle={{ color: '#722ed1' }}
            />
          </Card>
        </Col>
      </Row>

      <Row gutter={[16, 16]} style={{ marginTop: 16 }}>
        <Col span={6}>
          <Card title="波动率">
            <div style={{ textAlign: 'center', padding: '20px 0' }}>
              <div style={{ fontSize: 32, fontWeight: 'bold', color: '#1890ff' }}>
                {riskMetrics?.volatility?.toFixed(2)}%
              </div>
              <div style={{ color: '#999', marginTop: 8 }}>年化波动率</div>
            </div>
            <Progress
              percent={Math.min(100, riskMetrics?.volatility || 0) * 2}
              status={riskMetrics?.volatility > 30 ? 'exception' : 'active'}
              strokeColor={{
                '0%': '#52c41a',
                '50%': '#faad14',
                '100%': '#ff4d4f',
              }}
            />
          </Card>
        </Col>
        <Col span={6}>
          <Card title="夏普比率">
            <div style={{ textAlign: 'center', padding: '20px 0' }}>
              <div style={{ fontSize: 32, fontWeight: 'bold', color: '#52c41a' }}>
                {riskMetrics?.sharpe_ratio?.toFixed(2)}
              </div>
              <div style={{ color: '#999', marginTop: 8 }}>风险调整收益</div>
            </div>
            <div style={{ fontSize: 12, color: '#666' }}>
              {(riskMetrics?.sharpe_ratio || 0) > 1 ? (
                <span style={{ color: '#52c41a' }}>良好 - 风险调整后收益优秀</span>
              ) : (riskMetrics?.sharpe_ratio || 0) > 0.5 ? (
                <span style={{ color: '#faad14' }}>一般 - 风险收益平衡</span>
              ) : (
                <span style={{ color: '#ff4d4f' }}>较差 - 风险收益比偏低</span>
              )}
            </div>
          </Card>
        </Col>
        <Col span={6}>
          <Card title="Beta系数">
            <div style={{ textAlign: 'center', padding: '20px 0' }}>
              <div style={{ fontSize: 32, fontWeight: 'bold', color: '#13c2c2' }}>
                {riskMetrics?.beta?.toFixed(2)}
              </div>
              <div style={{ color: '#999', marginTop: 8 }}>市场敏感度</div>
            </div>
            <div style={{ fontSize: 12, color: '#666' }}>
              {(riskMetrics?.beta || 0) > 1 ? (
                <span>高于市场波动</span>
              ) : (
                <span>低于市场波动</span>
              )}
            </div>
          </Card>
        </Col>
        <Col span={6}>
          <Card title="最大回撤">
            <div style={{ textAlign: 'center', padding: '20px 0' }}>
              <div style={{ fontSize: 32, fontWeight: 'bold', color: '#ff4d4f' }}>
                -{riskMetrics?.max_drawdown?.toFixed(2)}%
              </div>
              <div style={{ color: '#999', marginTop: 8 }}>历史最大回撤</div>
            </div>
            <Progress
              percent={riskMetrics?.max_drawdown || 0}
              status="exception"
              strokeColor="#ff4d4f"
            />
          </Card>
        </Col>
      </Row>

      <Row gutter={[16, 16]} style={{ marginTop: 16 }}>
        <Col span={16}>
          <Card title="风险趋势">
            <ReactECharts option={getVarChartOption()} style={{ height: 300 }} />
          </Card>
        </Col>
        <Col span={8}>
          <Card title="希腊字母">
            <Table
              columns={greekColumns}
              dataSource={greekData}
              rowKey="name"
              size="small"
              pagination={false}
            />
          </Card>
        </Col>
      </Row>

      <Card
        title="对冲建议"
        style={{ marginTop: 16 }}
        extra={
          <Tag icon={<ThunderboltOutlined />} color="orange">
            {hedgeSuggestions.length} 条建议
          </Tag>
        }
      >
        {hedgeSuggestions.length === 0 ? (
          <div style={{ textAlign: 'center', padding: '30px 0', color: '#999' }}>
            <SafetyOutlined style={{ fontSize: 32, marginBottom: 8 }} />
            <div>当前风险可控，暂无对冲建议</div>
          </div>
        ) : (
          <List
            dataSource={hedgeSuggestions}
            renderItem={(item: any) => (
              <List.Item key={item.type}>
                <List.Item.Meta
                  title={
                    <Space>
                      <Tag color="blue">{item.type}</Tag>
                      <strong>{item.direction}</strong>
                    </Space>
                  }
                  description={`${item.action} - ${item.contract || ''} | 名义本金: $${item.notional?.toLocaleString()}`}
                />
                <Button size="small" type="primary">
                  执行
                </Button>
              </List.Item>
            )}
          />
        )}
      </Card>
    </div>
  )
}

export default RiskPage
