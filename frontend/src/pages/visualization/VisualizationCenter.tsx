import { Layout, Menu, Card, Row, Col, Tabs } from 'antd'
import {
  DashboardOutlined,
  BarChartOutlined,
  PieChartOutlined,
  LogoutOutlined,
} from '@ant-design/icons'
import { Outlet, useNavigate, useLocation } from 'react-router-dom'
import './VisualizationCenter.css'

const { Header, Sider, Content } = Layout

const VisualizationCenter = () => {
  const navigate = useNavigate()
  const location = useLocation()

  const menuItems = [
    { key: '/visualization', icon: <DashboardOutlined />, label: '仪表板中心' },
    { key: '/visualization/reports', icon: <BarChartOutlined />, label: '报表中心' },
    { key: '/visualization/charts', icon: <PieChartOutlined />, label: '图表库' },
  ]

  const handleMenuClick = ({ key }: { key: string }) => {
    navigate(key)
  }

  const handleLogout = () => {
    navigate('/login')
  }

  const dashboardTemplates = [
    { id: 1, name: '销售仪表板', description: '销售数据概览', type: 'sales' },
    { id: 2, name: '运营仪表板', description: '运营指标监控', type: 'operations' },
    { id: 3, name: '财务仪表板', description: '财务数据分析', type: 'finance' },
    { id: 4, name: '客服仪表板', description: '客服绩效统计', type: 'customer-service' },
  ]

  const tabItems = [
    {
      key: 'dashboards',
      label: '仪表板',
      children: (
        <Row gutter={[16, 16]}>
          {dashboardTemplates.map(dashboard => (
            <Col span={6} key={dashboard.id}>
              <Card
                hoverable
                className="dashboard-card"
                cover={
                  <div className="dashboard-preview">
                    [仪表板预览]
                  </div>
                }
              >
                <Card.Meta
                  title={dashboard.name}
                  description={dashboard.description}
                />
              </Card>
            </Col>
          ))}
        </Row>
      ),
    },
    {
      key: 'reports',
      label: '报表',
      children: (
        <div className="reports-content">
          <Card title="报表模板">
            <p>报表模板库</p>
          </Card>
        </div>
      ),
    },
    {
      key: 'templates',
      label: '模板库',
      children: (
        <div className="templates-content">
          <Card title="分析模板">
            <p>预置分析模板</p>
          </Card>
        </div>
      ),
    },
  ]

  return (
    <Layout className="visualization-layout">
      <Sider width={220} theme="dark">
        <div className="logo">
          <h2>WenSightBI</h2>
          <span>可视化中心</span>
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
            <span className="user-name">用户</span>
            <LogoutOutlined className="logout-icon" onClick={handleLogout} />
          </div>
        </Header>
        <Content className="content">
          <Tabs defaultActiveKey="dashboards" items={tabItems} />
          <Outlet />
        </Content>
      </Layout>
    </Layout>
  )
}

export default VisualizationCenter