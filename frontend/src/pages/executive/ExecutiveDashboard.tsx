import { Layout, Menu, Card, Row, Col, Statistic } from 'antd'
import {
  DashboardOutlined,
  BarChartOutlined,
  SettingOutlined,
  LogoutOutlined,
} from '@ant-design/icons'
import { Outlet, useNavigate, useLocation } from 'react-router-dom'
import './ExecutiveDashboard.css'

const { Header, Sider, Content } = Layout

const ExecutiveDashboard = () => {
  const navigate = useNavigate()
  const location = useLocation()

  const menuItems = [
    { key: '/executive', icon: <DashboardOutlined />, label: '经营概览' },
    { key: '/executive/analysis', icon: <BarChartOutlined />, label: '战略分析' },
    { key: '/executive/settings', icon: <SettingOutlined />, label: '设置' },
  ]

  const handleMenuClick = ({ key }: { key: string }) => {
    navigate(key)
  }

  const handleLogout = () => {
    navigate('/login')
  }

  return (
    <Layout className="executive-layout">
      <Sider width={220} theme="dark">
        <div className="logo">
          <h2>WenSightBI</h2>
          <span>高层管理</span>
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
            <span className="user-name">总经理</span>
            <LogoutOutlined className="logout-icon" onClick={handleLogout} />
          </div>
        </Header>
        <Content className="content">
          <Row gutter={[16, 16]}>
            <Col span={6}>
              <Card>
                <Statistic
                  title="本月营收"
                  value={12345678}
                  precision={2}
                  prefix="¥"
                  valueStyle={{ color: '#3f8600' }}
                />
              </Card>
            </Col>
            <Col span={6}>
              <Card>
                <Statistic
                  title="本月利润"
                  value={2345678}
                  precision={2}
                  prefix="¥"
                  valueStyle={{ color: '#1890ff' }}
                />
              </Card>
            </Col>
            <Col span={6}>
              <Card>
                <Statistic
                  title="同比增长"
                  value={15.6}
                  precision={1}
                  suffix="%"
                  valueStyle={{ color: '#cf1322' }}
                />
              </Card>
            </Col>
            <Col span={6}>
              <Card>
                <Statistic
                  title="环比增长"
                  value={8.2}
                  precision={1}
                  suffix="%"
                  valueStyle={{ color: '#52c41a' }}
                />
              </Card>
            </Col>
          </Row>
          <Row gutter={[16, 16]} style={{ marginTop: 16 }}>
            <Col span={24}>
              <Card title="营收趋势">
                <div className="chart-placeholder">
                  [营收趋势图表]
                </div>
              </Card>
            </Col>
          </Row>
          <Outlet />
        </Content>
      </Layout>
    </Layout>
  )
}

export default ExecutiveDashboard