import React, { useEffect, useState } from 'react'
import { Table, Tag, Input, Select, Card, Row, Col } from 'antd'
import { SearchOutlined } from '@ant-design/icons'
import { marketDataApi } from '../api/endpoints'

const { Option } = Select

const MarketPage: React.FC = () => {
  const [marketData, setMarketData] = useState<any[]>([])
  const [loading, setLoading] = useState(false)
  const [marketType, setMarketType] = useState<string>('')
  const [keyword, setKeyword] = useState('')

  useEffect(() => {
    loadMarketData()
    const interval = setInterval(loadMarketData, 3000)
    return () => clearInterval(interval)
  }, [marketType])

  const loadMarketData = async () => {
    setLoading(true)
    try {
      const response = await marketDataApi.list(marketType || undefined)
      let data = response.data
      if (keyword) {
        data = data.filter((item: any) =>
          item.symbol.toLowerCase().includes(keyword.toLowerCase()) ||
          item.symbol_name?.toLowerCase().includes(keyword.toLowerCase())
        )
      }
      setMarketData(data)
    } catch (error) {
      console.error('Failed to load market data:', error)
    } finally {
      setLoading(false)
    }
  }

  const getMarketTypeColor = (type: string) => {
    const colors: Record<string, string> = {
      stock: 'blue',
      forex: 'green',
      crypto: 'orange',
      futures: 'purple',
    }
    return colors[type] || 'default'
  }

  const getMarketTypeText = (type: string) => {
    const texts: Record<string, string> = {
      stock: '股票',
      forex: '外汇',
      crypto: '加密货币',
      futures: '期货',
    }
    return texts[type] || type
  }

  const columns = [
    {
      title: '代码',
      dataIndex: 'symbol',
      key: 'symbol',
      width: 120,
      fixed: 'left' as const,
      render: (text: string) => <strong>{text}</strong>,
    },
    {
      title: '名称',
      dataIndex: 'symbol_name',
      key: 'symbol_name',
      width: 200,
    },
    {
      title: '市场类型',
      dataIndex: 'market_type',
      key: 'market_type',
      width: 100,
      render: (type: string) => (
        <Tag color={getMarketTypeColor(type)}>{getMarketTypeText(type)}</Tag>
      ),
    },
    {
      title: '交易所',
      dataIndex: 'exchange',
      key: 'exchange',
      width: 100,
    },
    {
      title: '最新价',
      dataIndex: 'price',
      key: 'price',
      width: 120,
      align: 'right' as const,
      render: (val: number) => (
        <span style={{ fontWeight: 'bold' }}>
          {val?.toLocaleString(undefined, { maximumFractionDigits: 4 })}
        </span>
      ),
    },
    {
      title: '涨跌额',
      dataIndex: 'change',
      key: 'change',
      width: 120,
      align: 'right' as const,
      render: (val: number) => (
        <span style={{ color: val >= 0 ? '#52c41a' : '#ff4d4f' }}>
          {val >= 0 ? '+' : ''}{val?.toFixed(4)}
        </span>
      ),
    },
    {
      title: '涨跌幅',
      dataIndex: 'change_pct',
      key: 'change_pct',
      width: 100,
      align: 'right' as const,
      render: (val: number) => (
        <Tag color={val >= 0 ? 'green' : 'red'}>
          {val >= 0 ? '+' : ''}{val?.toFixed(2)}%
        </Tag>
      ),
    },
    {
      title: '开盘价',
      dataIndex: 'open_price',
      key: 'open_price',
      width: 120,
      align: 'right' as const,
      render: (val: number) => val?.toLocaleString(undefined, { maximumFractionDigits: 4 }),
    },
    {
      title: '最高价',
      dataIndex: 'high_price',
      key: 'high_price',
      width: 120,
      align: 'right' as const,
      render: (val: number) => <span style={{ color: '#52c41a' }}>{val?.toFixed(4)}</span>,
    },
    {
      title: '最低价',
      dataIndex: 'low_price',
      key: 'low_price',
      width: 120,
      align: 'right' as const,
      render: (val: number) => <span style={{ color: '#ff4d4f' }}>{val?.toFixed(4)}</span>,
    },
    {
      title: '成交量',
      dataIndex: 'volume',
      key: 'volume',
      width: 120,
      align: 'right' as const,
      render: (val: number) => val?.toLocaleString(),
    },
    {
      title: '买价',
      dataIndex: 'bid_price',
      key: 'bid_price',
      width: 100,
      align: 'right' as const,
      render: (val: number) => val?.toFixed(4),
    },
    {
      title: '卖价',
      dataIndex: 'ask_price',
      key: 'ask_price',
      width: 100,
      align: 'right' as const,
      render: (val: number) => val?.toFixed(4),
    },
  ]

  return (
    <div>
      <Card style={{ marginBottom: 16 }}>
        <Row gutter={16} align="middle">
          <Col span={12}>
            <Input
              prefix={<SearchOutlined />}
              placeholder="搜索股票代码或名称..."
              value={keyword}
              onChange={(e) => setKeyword(e.target.value)}
              onPressEnter={loadMarketData}
              style={{ maxWidth: 300 }}
            />
          </Col>
          <Col span={12} style={{ textAlign: 'right' }}>
            <Select
              defaultValue=""
              style={{ width: 150 }}
              onChange={setMarketType}
            >
              <Option value="">全部市场</Option>
              <Option value="stock">股票</Option>
              <Option value="forex">外汇</Option>
              <Option value="crypto">加密货币</Option>
              <Option value="futures">期货</Option>
            </Select>
          </Col>
        </Row>
      </Card>

      <Card>
        <Table
          columns={columns}
          dataSource={marketData}
          rowKey="symbol"
          loading={loading}
          scroll={{ x: 1400 }}
          pagination={{
            pageSize: 20,
            showSizeChanger: true,
            showTotal: (total) => `共 ${total} 条`,
          }}
        />
      </Card>
    </div>
  )
}

export default MarketPage
