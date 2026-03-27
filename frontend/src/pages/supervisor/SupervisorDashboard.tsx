import { Layout, Menu, Card, Button, Input, List, Tag } from 'antd'
import {
  DashboardOutlined,
  FileTextOutlined,
  LineChartOutlined,
  LogoutOutlined,
  PlusOutlined,
} from '@ant-design/icons'
import { Outlet, useNavigate, useLocation } from 'react-router-dom'
import { useState } from 'react'
import './SupervisorDashboard.css'

const { Header, Sider, Content } = Layout
const { TextArea } = Input

const SupervisorDashboard = () => {
  const navigate = useNavigate()
  const location = useLocation()
  const [queryText, setQueryText] = useState('')

  const menuItems = [
    { key: '/supervisor', icon: <DashboardOutlined />, label: '业务监控' },
    { key: '/supervisor/queries', icon: <FileTextOutlined />, label: '查询历史' },
    { key: '/supervisor/reports', icon: <LineChartOutlined />, label: '报表中心' },
  ]

  const handleMenuClick = ({ key }: { key: string }) => {
    navigate(key)
  }

  const handleLogout = () => {
    navigate('/login')
  }

  const handleSubmitQuery = () => {
    console.log('Submit query:', queryText)
    // TODO: 提交查询需求
  }

  const recentQueries = [
    { id: 1, title: '本月销售数据查询', status: 'completed', time: '2024-01-15 10:30' },
    { id: 2, title: '客户满意度统计', status: 'pending', time: '2024-01-15 09:15' },
    { id: 3, title: '上周订单分析', status: 'approved', time: '2024-01-14 16:45' },
  ]

  const statusColors: Record<string, string> = {
    completed: 'green',
    pending: 'orange',
    approved: 'blue',
    rejected: 'red',
  }

  const statusText: Record<string, string> = {
    completed: '已完成',
    pending: '待审核',
    approved: '已通过',
    rejected: '已驳回',
  }

  return (
    <Layout className="supervisor-layout">
      <Sider width={220} theme="dark">
        <div className="logo">
          <h2>WenSightBI</h2>
          <span>业务主管</span>
        </div>
        <Menu
          theme="dark"
          mode="inline"
          selectedKeys={[location.pathname]}
          items={menuItems}
          onClick={handleMenuClick}
        />
      </Sider>
      <Layout>
        <Header className="header">
          <div className="header-right">
            <span className="user-name">客服主管</span>
            <LogoutOutlined className="logout-icon" onClick={handleLogout} />
          </div>
        </Header>
        <Content className="content">
          <Card title="提交查询需求" className="query-card">
            <TextArea
              rows={4}
              placeholder="描述您的数据需求，例如：查询本月各区域销售数据..."
              value={queryText}
              onChange={(e) => setQueryText(e.target.value)}
            />
            <div className="query-actions">
              <Button type="primary" icon={<PlusOutlined />} onClick={handleSubmitQuery}>
                提交需求
              </Button>
            </div>
          </Card>
          
          <Card title="最近查询" style={{ marginTop: 16 }}>
            <List
              dataSource={recentQueries}
              renderItem={(item) => (
                <List.Item>
                  <List.Item.Meta
                    title={item.title}
                    description={item.time}
                  />
                  <Tag color={statusColors[item.status]}>{statusText[item.status]}</Tag>
                </List.Item>
              )}
            />
          </Card>
          <Outlet />
        </Content>
      </Layout>
    </Layout>
  )
}

export default SupervisorDashboard