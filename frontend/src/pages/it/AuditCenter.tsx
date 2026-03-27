import { Layout, Menu, Card, Table, Tag, Button, Space, Modal, Input, Tabs } from 'antd'
import {
  AuditOutlined,
  CheckCircleOutlined,
  CloseCircleOutlined,
  LogoutOutlined,
} from '@ant-design/icons'
import { useNavigate, useLocation } from 'react-router-dom'
import { useState } from 'react'
import './AuditCenter.css'

const { Header, Sider, Content } = Layout
const { TextArea } = Input

const AuditCenter = () => {
  const navigate = useNavigate()
  const location = useLocation()
  const [selectedRecord, setSelectedRecord] = useState<any>(null)
  const [rejectModalVisible, setRejectModalVisible] = useState(false)
  const [rejectReason, setRejectReason] = useState('')

  const menuItems = [
    { key: '/it/workspace', label: '工作台' },
    { key: '/it/audit', icon: <AuditOutlined />, label: '审核中心' },
    { key: '/it/agent', label: 'Agent工作台' },
    { key: '/it/datasource', label: '数据源管理' },
  ]

  const handleMenuClick = ({ key }: { key: string }) => {
    navigate(key)
  }

  const handleLogout = () => {
    navigate('/login')
  }

  const auditData = [
    { 
      key: '1', 
      type: '需求分析', 
      content: '销售仪表板需求分析', 
      requester: '张三', 
      department: '销售部',
      time: '2024-01-15 10:30',
      status: 'pending',
      agentOutput: '识别到主题域: 销售\n维度: 区域、时间\n指标: 销售额'
    },
    { 
      key: '2', 
      type: '数据源', 
      content: 'ERP订单表映射', 
      requester: '李四', 
      department: 'IT部',
      time: '2024-01-15 09:15',
      status: 'pending',
      agentOutput: '源表: orders\n字段映射: order_id, customer_id, amount...'
    },
    { 
      key: '3', 
      type: '建模设计', 
      content: '销售事实表设计', 
      requester: '王五', 
      department: 'IT部',
      time: '2024-01-15 08:45',
      status: 'pending',
      agentOutput: '事实表: fact_sales\n维度: dim_region, dim_date\n度量: sales_amount'
    },
    { 
      key: '4', 
      type: 'ETL脚本', 
      content: '客户数据同步脚本', 
      requester: '赵六', 
      department: 'IT部',
      time: '2024-01-14 16:30',
      status: 'approved',
      agentOutput: '抽取脚本已生成...'
    },
    { 
      key: '5', 
      type: 'SQL查询', 
      content: '月度销售报表查询', 
      requester: '张三', 
      department: '销售部',
      time: '2024-01-14 15:00',
      status: 'rejected',
      agentOutput: 'SELECT ... FROM fact_sales ...'
    },
  ]

  const statusColors: Record<string, string> = {
    pending: 'orange',
    approved: 'green',
    rejected: 'red',
  }

  const statusText: Record<string, string> = {
    pending: '待审核',
    approved: '已通过',
    rejected: '已驳回',
  }

  const columns = [
    { title: '审核类型', dataIndex: 'type', key: 'type' },
    { title: '内容描述', dataIndex: 'content', key: 'content' },
    { title: '请求人', dataIndex: 'requester', key: 'requester' },
    { title: '部门', dataIndex: 'department', key: 'department' },
    { title: '提交时间', dataIndex: 'time', key: 'time' },
    { 
      title: '状态', 
      dataIndex: 'status', 
      key: 'status',
      render: (status: string) => (
        <Tag color={statusColors[status]}>{statusText[status]}</Tag>
      )
    },
    {
      title: '操作',
      key: 'action',
      render: (_: any, record: any) => (
        <Space>
          <Button type="link" onClick={() => setSelectedRecord(record)}>
            查看
          </Button>
          {record.status === 'pending' && (
            <>
              <Button 
                type="link" 
                style={{ color: '#52c41a' }}
                icon={<CheckCircleOutlined />}
                onClick={() => handleApprove(record)}
              >
                通过
              </Button>
              <Button 
                type="link" 
                danger
                icon={<CloseCircleOutlined />}
                onClick={() => {
                  setSelectedRecord(record)
                  setRejectModalVisible(true)
                }}
              >
                驳回
              </Button>
            </>
          )}
        </Space>
      ),
    },
  ]

  const handleApprove = (record: any) => {
    console.log('Approve:', record)
    // TODO: 调用审核通过API
  }

  const handleReject = () => {
    console.log('Reject:', selectedRecord, rejectReason)
    setRejectModalVisible(false)
    setRejectReason('')
    // TODO: 调用审核驳回API
  }

  const tabItems = [
    {
      key: 'all',
      label: '全部',
      children: (
        <Table
          columns={columns}
          dataSource={auditData}
          pagination={{ pageSize: 10 }}
        />
      ),
    },
    {
      key: 'pending',
      label: '待审核',
      children: (
        <Table
          columns={columns}
          dataSource={auditData.filter(d => d.status === 'pending')}
          pagination={{ pageSize: 10 }}
        />
      ),
    },
    {
      key: 'approved',
      label: '已通过',
      children: (
        <Table
          columns={columns}
          dataSource={auditData.filter(d => d.status === 'approved')}
          pagination={{ pageSize: 10 }}
        />
      ),
    },
    {
      key: 'rejected',
      label: '已驳回',
      children: (
        <Table
          columns={columns}
          dataSource={auditData.filter(d => d.status === 'rejected')}
          pagination={{ pageSize: 10 }}
        />
      ),
    },
  ]

  return (
    <Layout className="audit-layout">
      <Sider width={220} theme="dark">
        <div className="logo">
          <h2>WenSightBI</h2>
          <span>审核中心</span>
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
          <Card>
            <Tabs defaultActiveKey="all" items={tabItems} />
          </Card>

          <Modal
            title="审核详情"
            open={!!selectedRecord && !rejectModalVisible}
            onCancel={() => setSelectedRecord(null)}
            footer={selectedRecord?.status === 'pending' ? (
              <Space>
                <Button onClick={() => setSelectedRecord(null)}>取消</Button>
                <Button 
                  danger
                  onClick={() => setRejectModalVisible(true)}
                >
                  驳回
                </Button>
                <Button type="primary" onClick={() => handleApprove(selectedRecord)}>
                  通过
                </Button>
              </Space>
            ) : null}
            width={700}
          >
            {selectedRecord && (
              <div>
                <p><strong>审核类型:</strong> {selectedRecord.type}</p>
                <p><strong>内容描述:</strong> {selectedRecord.content}</p>
                <p><strong>请求人:</strong> {selectedRecord.requester} ({selectedRecord.department})</p>
                <p><strong>提交时间:</strong> {selectedRecord.time}</p>
                <div style={{ marginTop: 16 }}>
                  <strong>Agent生成内容:</strong>
                  <pre style={{ 
                    background: '#f6f8fa', 
                    padding: 12, 
                    borderRadius: 6,
                    marginTop: 8,
                    maxHeight: 300,
                    overflow: 'auto'
                  }}>
                    {selectedRecord.agentOutput}
                  </pre>
                </div>
              </div>
            )}
          </Modal>

          <Modal
            title="驳回原因"
            open={rejectModalVisible}
            onOk={handleReject}
            onCancel={() => {
              setRejectModalVisible(false)
              setRejectReason('')
            }}
          >
            <TextArea
              rows={4}
              placeholder="请输入驳回原因..."
              value={rejectReason}
              onChange={(e) => setRejectReason(e.target.value)}
            />
          </Modal>
        </Content>
      </Layout>
    </Layout>
  )
}

export default AuditCenter