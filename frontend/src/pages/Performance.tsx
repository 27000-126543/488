import React, { useEffect, useState } from 'react'
import {
  Card,
  Row,
  Col,
  Statistic,
  Select,
  Tabs,
  Table,
  Tag,
  Form,
  DatePicker,
  InputNumber,
  Button,
  Space,
  message,
} from 'antd'
import {
  RiseOutlined,
  FallOutlined,
  FundOutlined,
  BarChartOutlined,
  PieChartOutlined,
  HistoryOutlined,
  ReloadOutlined,
  DownloadOutlined,
} from '@ant-design/icons'
import ReactECharts from 'echarts-for-react'
import { performanceApi, portfolioApi } from '../api/endpoints'
import { useAuthStore } from '../store/auth'

const { RangePicker } = DatePicker
const { Option } = Select

const PerformancePage: React.FC = () => {
  const [portfolios, setPortfolios] = useState<any[]>([])
  const [selectedPortfolio, setSelectedPortfolio] = useState<number | null>(null)
  const [period, setPeriod] = useState('1M')
  const [overview, setOverview] = useState<any>(null)
  const [returns, setReturns] = useState<any[]>([])
  const [allocation, setAllocation] = useState<any[]>([])
  const [backtestResult, setBacktestResult] = useState<any>(null)
  const [form] = Form.useForm()
  const { user } = useAuthStore()

  useEffect(() => {
    loadPortfolios()
  }, [])

  useEffect(() => {
    if (selectedPortfolio) {
      loadPerformanceData(selectedPortfolio)
    }
  }, [selectedPortfolio, period])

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

  const loadPerformanceData = async (portfolioId: number) => {
    try {
      const [overviewRes, returnsRes, allocationRes] = await Promise.all([
        performanceApi.getOverview(portfolioId),
        performanceApi.getReturns(portfolioId, period),
        performanceApi.getAllocation(portfolioId),
      ])

      setOverview(overviewRes.data)
      setReturns(returnsRes.data)
      setAllocation(allocationRes.data)
    } catch (error) {
      console.error('Failed to load performance data:', error)
    }
  }

  const handleBacktest = async (values: any) => {
    try {
      const response = await performanceApi.backtest({
        portfolio_id: selectedPortfolio,
        start_date: values.date_range[0].format('YYYY-MM-DD'),
        end_date: values.date_range[1].format('YYYY-MM-DD'),
        initial_capital: values.initial_capital,
        benchmark: 'SPX',
      })
      setBacktestResult(response.data)
      message.success('回测完成')
    } catch (error) {
      console.error('Backtest failed:', error)
      message.error('回测失败')
    }
  }

  const getReturnsChartOption = () => {
    const dates = returns.map((r: any) => r.date)
    const portfolioReturns = returns.map((r: any) => r.cumulative_return)
    const benchmarkReturns = returns.map((r: any) => {
      let cum = 0
      return cum
    })

    let cumBenchmark = 0
    const benchmarkData = returns.map((r: any) => {
      cumBenchmark += r.benchmark_return || 0
      return cumBenchmark
    })

    return {
      tooltip: {
        trigger: 'axis',
        formatter: (params: any) => {
          let result = params[0].axisValue + '<br/>'
          params.forEach((param: any) => {
            result += `${param.marker} ${param.seriesName}: ${param.value.toFixed(2)}%<br/>`
          })
          return result
        },
      },
      legend: {
        data: ['组合收益', '基准收益'],
      },
      grid: {
        left: '3%',
        right: '4%',
        bottom: '3%',
        containLabel: true,
      },
      xAxis: {
        type: 'category',
        data: dates,
        axisLabel: { rotate: 45, fontSize: 10 },
      },
      yAxis: {
        type: 'value',
        axisLabel: { formatter: '{value}%' },
      },
      series: [
        {
          name: '组合收益',
          type: 'line',
          data: portfolioReturns,
          smooth: true,
          lineStyle: { width: 2 },
          itemStyle: { color: '#1890ff' },
          areaStyle: { opacity: 0.1 },
        },
        {
          name: '基准收益',
          type: 'line',
          data: benchmarkData,
          smooth: true,
          lineStyle: { width: 2, type: 'dashed' },
          itemStyle: { color: '#999' },
        },
      ],
    }
  }

  const getAllocationChartOption = () => {
    const data = allocation.map((a: any) => ({
      value: a.market_value,
      name: a.symbol,
    }))

    return {
      tooltip: {
        trigger: 'item',
        formatter: '{b}<br/>市值: ${c}<br/>占比: {d}%',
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
              fontSize: 18,
              fontWeight: 'bold',
            },
          },
          data: data,
        },
      ],
    }
  }

  const getBacktestChartOption = () => {
    if (!backtestResult) return {}

    const data = backtestResult.records || []
    const dates = data.map((r: any) => r.date)
    const portfolioData = data.map((r: any) => r.cumulative_return)
    const benchmarkData = data.map((r: any) => r.benchmark_return)

    return {
      tooltip: {
        trigger: 'axis',
      },
      legend: {
        data: ['策略收益', '基准收益'],
      },
      grid: {
        left: '3%',
        right: '4%',
        bottom: '3%',
        containLabel: true,
      },
      xAxis: {
        type: 'category',
        data: dates,
        axisLabel: { rotate: 45, fontSize: 10 },
      },
      yAxis: {
        type: 'value',
        axisLabel: { formatter: '{value}%' },
      },
      series: [
        {
          name: '策略收益',
          type: 'line',
          data: portfolioData,
          smooth: true,
          itemStyle: { color: '#52c41a' },
        },
        {
          name: '基准收益',
          type: 'line',
          data: benchmarkData,
          smooth: true,
          lineStyle: { type: 'dashed' },
          itemStyle: { color: '#999' },
        },
      ],
    }
  }

  const allocationColumns = [
    {
      title: '标的',
      dataIndex: 'symbol',
      key: 'symbol',
      width: 100,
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
      title: '市值',
      dataIndex: 'market_value',
      key: 'market_value',
      width: 140,
      align: 'right' as const,
      render: (val: number) => `$${val?.toLocaleString()}`,
    },
    {
      title: '占比',
      dataIndex: 'weight',
      key: 'weight',
      width: 100,
      render: (val: number) => `${val?.toFixed(2)}%`,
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
  ]

  const tabItems = [
    {
      key: 'overview',
      label: (
        <Space>
          <BarChartOutlined />
          概览
        </Space>
      ),
      children: (
        <div>
          <Row gutter={[16, 16]}>
            <Col span={6}>
              <Card>
                <Statistic
                  title="总收益率"
                  value={overview?.metrics?.total_return || 0}
                  precision={2}
                  suffix="%"
                  prefix={
                    (overview?.metrics?.total_return || 0) >= 0 ? (
                      <RiseOutlined />
                    ) : (
                      <FallOutlined />
                    )
                  }
                  valueStyle={{
                    color: (overview?.metrics?.total_return || 0) >= 0 ? '#52c41a' : '#ff4d4f',
                  }}
                />
              </Card>
            </Col>
            <Col span={6}>
              <Card>
                <Statistic
                  title="年化收益率"
                  value={overview?.metrics?.annualized_return || 0}
                  precision={2}
                  suffix="%"
                  valueStyle={{ color: '#1890ff' }}
                />
              </Card>
            </Col>
            <Col span={6}>
              <Card>
                <Statistic
                  title="夏普比率"
                  value={overview?.metrics?.sharpe_ratio || 0}
                  precision={2}
                  valueStyle={{ color: '#722ed1' }}
                />
              </Card>
            </Col>
            <Col span={6}>
              <Card>
                <Statistic
                  title="最大回撤"
                  value={overview?.metrics?.max_drawdown || 0}
                  precision={2}
                  suffix="%"
                  valueStyle={{ color: '#ff4d4f' }}
                />
              </Card>
            </Col>
          </Row>

          <Row gutter={[16, 16]} style={{ marginTop: 16 }}>
            <Col span={8}>
              <Card>
                <Statistic
                  title="波动率"
                  value={overview?.metrics?.volatility || 0}
                  precision={2}
                  suffix="%"
                  valueStyle={{ color: '#fa8c16' }}
                />
              </Card>
            </Col>
            <Col span={8}>
              <Card>
                <Statistic
                  title="超额收益"
                  value={overview?.metrics?.excess_return || 0}
                  precision={2}
                  suffix="%"
                  valueStyle={{ color: '#13c2c2' }}
                />
              </Card>
            </Col>
            <Col span={8}>
              <Card>
                <Statistic
                  title="胜率"
                  value={overview?.metrics?.win_rate || 0}
                  precision={2}
                  suffix="%"
                  valueStyle={{ color: '#52c41a' }}
                />
              </Card>
            </Col>
          </Row>

          <Card title="收益曲线" style={{ marginTop: 16 }}>
            <ReactECharts option={getReturnsChartOption()} style={{ height: 350 }} />
          </Card>
        </div>
      ),
    },
    {
      key: 'allocation',
      label: (
        <Space>
          <PieChartOutlined />
          资产配置
        </Space>
      ),
      children: (
        <Row gutter={16}>
          <Col span={8}>
            <Card title="配置饼图">
              <ReactECharts option={getAllocationChartOption()} style={{ height: 300 }} />
            </Card>
          </Col>
          <Col span={16}>
            <Card title="持仓明细">
              <Table
                columns={allocationColumns}
                dataSource={allocation}
                rowKey="symbol"
                pagination={false}
              />
            </Card>
          </Col>
        </Row>
      ),
    },
    {
      key: 'backtest',
      label: (
        <Space>
          <HistoryOutlined />
          回测
        </Space>
      ),
      children: (
        <div>
          <Card style={{ marginBottom: 16 }}>
            <Form form={form} layout="inline" onFinish={handleBacktest}>
              <Form.Item label="时间范围" name="date_range" rules={[{ required: true, message: '请选择时间范围' }]}>
                <RangePicker />
              </Form.Item>
              <Form.Item
                label="初始资金"
                name="initial_capital"
                initialValue={1000000}
                rules={[{ required: true, message: '请输入初始资金' }]}
              >
                <InputNumber min={10000} step={10000} style={{ width: 150 }} />
              </Form.Item>
              <Form.Item label="基准" name="benchmark" initialValue="SPX">
                <Select style={{ width: 120 }}>
                  <Option value="SPX">S&P 500</Option>
                  <Option value="NASDAQ">NASDAQ</Option>
                  <Option value="DOW">道琼斯</Option>
                </Select>
              </Form.Item>
              <Form.Item>
                <Button type="primary" htmlType="submit">
                  开始回测
                </Button>
              </Form.Item>
            </Form>
          </Card>

          {backtestResult && (
            <>
              <Row gutter={[16, 16]} style={{ marginBottom: 16 }}>
                <Col span={6}>
                  <Card>
                    <Statistic
                      title="总收益率"
                      value={backtestResult.metrics?.total_return || 0}
                      precision={2}
                      suffix="%"
                      valueStyle={{ color: '#52c41a' }}
                    />
                  </Card>
                </Col>
                <Col span={6}>
                  <Card>
                    <Statistic
                      title="夏普比率"
                      value={backtestResult.metrics?.sharpe_ratio || 0}
                      precision={2}
                      valueStyle={{ color: '#722ed1' }}
                    />
                  </Card>
                </Col>
                <Col span={6}>
                  <Card>
                    <Statistic
                      title="最大回撤"
                      value={backtestResult.metrics?.max_drawdown || 0}
                      precision={2}
                      suffix="%"
                      valueStyle={{ color: '#ff4d4f' }}
                    />
                  </Card>
                </Col>
                <Col span={6}>
                  <Card>
                    <Statistic
                      title="最终价值"
                      value={backtestResult.metrics?.final_value || 0}
                      precision={2}
                      prefix="$"
                      valueStyle={{ color: '#1890ff' }}
                    />
                  </Card>
                </Col>
              </Row>

              <Card title="回测收益曲线">
                <ReactECharts option={getBacktestChartOption()} style={{ height: 350 }} />
              </Card>
            </>
          )}
        </div>
      ),
    },
  ]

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
          <span>时间周期：</span>
          <Select defaultValue="1M" style={{ width: 120 }} onChange={setPeriod}>
            <Option value="1W">近1周</Option>
            <Option value="1M">近1月</Option>
            <Option value="3M">近3月</Option>
            <Option value="6M">近6月</Option>
            <Option value="1Y">近1年</Option>
            <Option value="ALL">全部</Option>
          </Select>
        </Space>
      </Card>

      <Card>
        <Tabs defaultActiveKey="overview" items={tabItems} />
      </Card>
    </div>
  )
}

export default PerformancePage
