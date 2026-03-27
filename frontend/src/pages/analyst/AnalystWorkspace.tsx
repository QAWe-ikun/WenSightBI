import { Layout, Menu, Card, Tabs } from 'antd'
import {
  DashboardOutlined,
  CodeOutlined,
  BarChartOutlined,
  LogoutOutlined,
} from '@ant-design/icons'
import { Outlet, useNavigate, useLocation } from 'react-router-dom'
import './AnalystWorkspace.css'

const { Header, Sider, Content } = Layout

const AnalystWorkspace = () => {
  const navigate = useNavigate()
  const location = useLocation()

  const menuItems = [
    { key: '/analyst', icon: <DashboardOutlined />, label: '分析工作台' },
    { key: '/analyst/sql', icon: <CodeOutlined />, label: 'SQL编辑器' },
    { key: '/analyst/visual', icon: <BarChartOutlined />, label: '可视化编辑' },
  ]

  const handleMenuClick = ({ key }: { key: string }) => {
    navigate(key)
  }

  const handleLogout = () => {
    navigate('/login')
  }

  const tabItems = [
    {
      key: 'analysis',
      label: '数据分析',
      children: (
        <div className="analysis-content">
          <Card title="分析工具">
            <p>高级分析工具组件</p>
          </Card>
        </div>
      ),
    },
    {
      key: 'visualization',
      label: '可视化',
      children: (
        <div className="visualization-content">
          <Card title="可视化编辑器">
            <p>可视化编辑器组件</p>
          </Card>
        </div>
      ),
    },
    {
      key: 'templates',
      label: '分析模板',
      children: (
        <div className="templates-content">
          <Card title="分析模板库">
            <p>预置分析模板</p>
          </Card>
        </div>
      ),
    },
  ]

  return (
    <Layout className="analyst-layout">
      <Sider width={220} theme="dark">
        <div className="logo">
          <h2>WenSightBI</h2>
          <span>数据分析师</span>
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
            <span className="user-name">数据分析师</span>
            <LogoutOutlined className="logout-icon" onClick={handleLogout} />
          </div>
        </Header>
        <Content className="content">
          <Tabs defaultActiveKey="analysis" items={tabItems} />
          <Outlet />
        </Content>
      </Layout>
    </Layout>
  )
}

export default AnalystWorkspace