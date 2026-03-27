import { Layout, Menu, Card, Row, Col, Table } from 'antd'
import {
  DashboardOutlined,
  TeamOutlined,
  BarChartOutlined,
  SettingOutlined,
  LogoutOutlined,
} from '@ant-design/icons'
import { Outlet, useNavigate, useLocation } from 'react-router-dom'
import './ManagerDashboard.css'

const { Header, Sider, Content } = Layout

const ManagerDashboard = () => {
  const navigate = useNavigate()
  const location = useLocation()

  const menuItems = [
    { key: '/manager', icon: <DashboardOutlined />, label: '部门概览' },
    { key: '/manager/team', icon: <TeamOutlined />, label: '团队绩效' },
    { key: '/manager/analysis', icon: <BarChartOutlined />, label: '跨部门分析' },
    { key: '/manager/settings', icon: <SettingOutlined />, label: '设置' },
  ]

  const handleMenuClick = ({ key }: { key: string }) => {
    navigate(key)
  }

  const handleLogout = () => {
    navigate('/login')
  }

  const performanceColumns = [
    { title: '员工', dataIndex: 'name', key: 'name' },
    { title: '查询提交数', dataIndex: 'queries', key: 'queries' },
    { title: '完成率', dataIndex: 'completionRate', key: 'completionRate' },
    { title: '平均响应时间', dataIndex: 'avgResponseTime', key: 'avgResponseTime' },
  ]

  const performanceData = [
    { key: '1', name: '张三', queries: 28, completionRate: '95%', avgResponseTime: '2.5h' },
    { key: '2', name: '李四', queries: 25, completionRate: '92%', avgResponseTime: '2.8h' },
    { key: '3', name: '王五', queries: 22, completionRate: '88%', avgResponseTime: '3.1h' },
  ]

  return (
    <Layout className="manager-layout">
      <Sider width={220} theme="dark">
        <div className="logo">
          <h2>WenSightBI</h2>
          <span>中层管理</span>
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
            <span className="user-name">部门总监</span>
            <LogoutOutlined className="logout-icon" onClick={handleLogout} />
          </div>
        </Header>
        <Content className="content">
          <Row gutter={[16, 16]}>
            <Col span={24}>
              <Card title="团队绩效概览">
                <Table
                  columns={performanceColumns}
                  dataSource={performanceData}
                  pagination={false}
                  size="small"
                />
              </Card>
            </Col>
          </Row>
          <Outlet />
        </Content>
      </Layout>
    </Layout>
  )
}

export default ManagerDashboard