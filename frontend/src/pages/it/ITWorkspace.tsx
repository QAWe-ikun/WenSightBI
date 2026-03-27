import { Layout, Menu, Card, Row, Col, Statistic, Table } from 'antd'
import {
  DashboardOutlined,
  AuditOutlined,
  RobotOutlined,
  DatabaseOutlined,
  SettingOutlined,
  LogoutOutlined,
} from '@ant-design/icons'
import { useNavigate, useLocation } from 'react-router-dom'
import './ITWorkspace.css'

const { Header, Sider, Content } = Layout

const ITWorkspace = () => {
  const navigate = useNavigate()
  const location = useLocation()

  const menuItems = [
    { key: '/it/workspace', icon: <DashboardOutlined />, label: '工作台' },
    { key: '/it/audit', icon: <AuditOutlined />, label: '审核中心' },
    { key: '/it/agent', icon: <RobotOutlined />, label: 'Agent工作台' },
    { key: '/it/datasource', icon: <DatabaseOutlined />, label: '数据源管理' },
    { key: '/it/settings', icon: <SettingOutlined />, label: '系统设置' },
  ]

  const handleMenuClick = ({ key }: { key: string }) => {
    navigate(key)
  }

  const handleLogout = () => {
    navigate('/login')
  }

  const pendingAudits = [
    { key: '1', type: '需求分析', content: '销售仪表板需求', requester: '张三', time: '10:30' },
    { key: '2', type: 'ETL脚本', content: '客户数据同步', requester: '李四', time: '09:15' },
    { key: '3', type: 'SQL查询', content: '月度报表查询', requester: '王五', time: '08:45' },
  ]

  const auditColumns = [
    { title: '类型', dataIndex: 'type', key: 'type' },
    { title: '内容', dataIndex: 'content', key: 'content' },
    { title: '请求人', dataIndex: 'requester', key: 'requester' },
    { title: '时间', dataIndex: 'time', key: 'time' },
  ]

  return (
    <Layout className="it-layout">
      <Sider width={220} theme="dark">
        <div className="logo">
          <h2>WenSightBI</h2>
          <span>IT工作台</span>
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
            <span className="user-name">IT管理员</span>
            <LogoutOutlined className="logout-icon" onClick={handleLogout} />
          </div>
        </Header>
        <Content className="content">
          <Row gutter={[16, 16]}>
            <Col span={6}>
              <Card>
                <Statistic
                  title="今日审核"
                  value={28}
                  suffix="项"
                  valueStyle={{ color: '#1890ff' }}
                />
              </Card>
            </Col>
            <Col span={6}>
              <Card>
                <Statistic
                  title="待处理"
                  value={5}
                  suffix="项"
                  valueStyle={{ color: '#faad14' }}
                />
              </Card>
            </Col>
            <Col span={6}>
              <Card>
                <Statistic
                  title="通过率"
                  value={92}
                  suffix="%"
                  valueStyle={{ color: '#52c41a' }}
                />
              </Card>
            </Col>
            <Col span={6}>
              <Card>
                <Statistic
                  title="平均耗时"
                  value={8}
                  suffix="分钟"
                />
              </Card>
            </Col>
          </Row>
          
          <Card title="待审核任务" style={{ marginTop: 16 }}>
            <Table
              columns={auditColumns}
              dataSource={pendingAudits}
              pagination={false}
              size="small"
            />
          </Card>
        </Content>
      </Layout>
    </Layout>
  )
}

export default ITWorkspace