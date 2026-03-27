import { Layout, Menu, Card, Input, Button, Steps, Space, message, Progress, Collapse } from 'antd'
import {
  RobotOutlined,
  PlayCircleOutlined,
  LogoutOutlined,
  CheckCircleOutlined,
  LoadingOutlined,
  CloseCircleOutlined,
} from '@ant-design/icons'
import { useNavigate, useLocation } from 'react-router-dom'
import { useState } from 'react'
import './AgentWorkspace.css'

const { Header, Sider, Content } = Layout
const { TextArea } = Input

interface WorkflowStep {
  key: string
  title: string
  status: 'pending' | 'running' | 'completed' | 'error'
  agentOutput?: string
  reviewStatus?: 'pending' | 'approved' | 'rejected'
}

const AgentWorkspace = () => {
  const navigate = useNavigate()
  const location = useLocation()
  const [requirement, setRequirement] = useState('')
  const [isRunning, setIsRunning] = useState(false)
  const [currentStep, setCurrentStep] = useState(-1)
  const [steps, setSteps] = useState<WorkflowStep[]>([
    { key: 'requirement', title: '需求理解', status: 'pending' },
    { key: 'datasource', title: '数据源识别', status: 'pending' },
    { key: 'modeling', title: '数据建模', status: 'pending' },
    { key: 'etl', title: 'ETL脚本', status: 'pending' },
    { key: 'sql', title: '指标SQL', status: 'pending' },
    { key: 'visualization', title: '可视化组件', status: 'pending' },
    { key: 'publish', title: '发布上线', status: 'pending' },
  ])

  const menuItems = [
    { key: '/it/workspace', label: '工作台' },
    { key: '/it/audit', label: '审核中心' },
    { key: '/it/agent', icon: <RobotOutlined />, label: 'Agent工作台' },
    { key: '/it/datasource', label: '数据源管理' },
  ]

  const handleMenuClick = ({ key }: { key: string }) => {
    navigate(key)
  }

  const handleLogout = () => {
    navigate('/login')
  }

  const handleStartWorkflow = async () => {
    if (!requirement.trim()) {
      message.warning('请输入需求描述')
      return
    }

    setIsRunning(true)
    setCurrentStep(0)

    // 模拟工作流执行
    for (let i = 0; i < steps.length; i++) {
      // 更新当前步骤为运行中
      setSteps(prev => prev.map((s, idx) => 
        idx === i ? { ...s, status: 'running' } : s
      ))
      setCurrentStep(i)

      // 模拟Agent处理
      await new Promise(resolve => setTimeout(resolve, 2000))

      // 更新步骤为完成
      setSteps(prev => prev.map((s, idx) => 
        idx === i ? { 
          ...s, 
          status: 'completed',
          agentOutput: generateMockOutput(s.key),
          reviewStatus: 'pending'
        } : s
      ))
    }

    setIsRunning(false)
    message.success('Agent工作流执行完成，等待审核')
  }

  const generateMockOutput = (stepKey: string): string => {
    const outputs: Record<string, string> = {
      requirement: '主题域: 销售\n维度: 区域、时间(月度)\n指标: 销售额\n分析类型: 趋势分析\n可视化建议: 折线图/柱状图',
      datasource: '数据源: ERP数据库\n源表: orders, customers, regions\n字段映射:\n  - orders.amount → sales_amount\n  - orders.region_id → region_id\n  - orders.order_date → order_date',
      modeling: '维度表:\n  - dim_region (区域维度)\n  - dim_date (时间维度)\n\n事实表:\n  - fact_sales (销售事实)\n\n指标定义:\n  - sales_amount (销售额, SUM)',
      etl: '-- 抽取脚本\nSELECT order_id, amount, region_id, order_date\nFROM orders\nWHERE order_date >= :start_date\n\n-- 转换规则\n1. 数据清洗: 去除空值\n2. 格式转换: 日期标准化\n3. 数据验证: 金额>0\n\n-- 加载策略\n增量加载，每日02:00执行',
      sql: 'SELECT\n  d.region_name,\n  t.month,\n  SUM(f.sales_amount) as sales\nFROM fact_sales f\nJOIN dim_region d ON f.region_id = d.id\nJOIN dim_date t ON f.date_id = t.id\nGROUP BY d.region_name, t.month\nORDER BY t.month, d.region_name',
      visualization: '图表类型: 多系列折线图\n配置:\n  - X轴: 月份\n  - Y轴: 销售额\n  - 图例: 区域\n  - 交互: 支持筛选、钻取\n\n组件ID: chart_sales_trend_001',
      publish: '权限配置: 销售部管理层可查看\n刷新策略: 每日03:00\n告警配置: 数据异常通知\n\n发布状态: 待审核',
    }
    return outputs[stepKey] || ''
  }

  const handleApproveStep = (stepIndex: number) => {
    setSteps(prev => prev.map((s, idx) => 
      idx === stepIndex ? { ...s, reviewStatus: 'approved' } : s
    ))
    message.success('审核通过')
  }

  const handleRejectStep = (stepIndex: number) => {
    setSteps(prev => prev.map((s, idx) => 
      idx === stepIndex ? { ...s, reviewStatus: 'rejected' } : s
    ))
    message.warning('已驳回，需要重新生成')
  }

  const getStepIcon = (step: WorkflowStep) => {
    if (step.status === 'running') return <LoadingOutlined />
    if (step.status === 'completed') {
      if (step.reviewStatus === 'approved') return <CheckCircleOutlined style={{ color: '#52c41a' }} />
      if (step.reviewStatus === 'rejected') return <CloseCircleOutlined style={{ color: '#ff4d4f' }} />
    }
    return null
  }

  const collapseItems = steps.map((step, index) => ({
    key: step.key,
    label: (
      <div className="step-header">
        <span>{step.title}</span>
        {step.status === 'completed' && (
          <Space>
            {step.reviewStatus === 'approved' && (
              <span style={{ color: '#52c41a' }}>已通过</span>
            )}
            {step.reviewStatus === 'rejected' && (
              <span style={{ color: '#ff4d4f' }}>已驳回</span>
            )}
            {step.reviewStatus === 'pending' && (
              <span style={{ color: '#faad14' }}>待审核</span>
            )}
          </Space>
        )}
      </div>
    ),
    children: step.agentOutput ? (
      <div>
        <pre className="agent-output">{step.agentOutput}</pre>
        {step.status === 'completed' && step.reviewStatus === 'pending' && (
          <Space style={{ marginTop: 12 }}>
            <Button size="small" onClick={() => handleRejectStep(index)}>
              驳回
            </Button>
            <Button type="primary" size="small" onClick={() => handleApproveStep(index)}>
              通过
            </Button>
          </Space>
        )}
      </div>
    ) : (
      <span style={{ color: '#999' }}>等待Agent生成...</span>
    ),
  }))

  return (
    <Layout className="agent-layout">
      <Sider width={220} theme="dark">
        <div className="logo">
          <h2>WenSightBI</h2>
          <span>Agent工作台</span>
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
          <Card title="需求输入" className="requirement-card">
            <TextArea
              rows={4}
              placeholder="描述您的需求，例如：我需要一个销售分析仪表板，能看到各区域月度销售趋势..."
              value={requirement}
              onChange={(e) => setRequirement(e.target.value)}
              disabled={isRunning}
            />
            <div className="requirement-actions">
              <Button
                type="primary"
                icon={<PlayCircleOutlined />}
                onClick={handleStartWorkflow}
                loading={isRunning}
                disabled={isRunning}
              >
                开始执行
              </Button>
            </div>
          </Card>

          <Card title="工作流进度" style={{ marginTop: 16 }}>
            <div className="workflow-progress">
              <Progress 
                percent={Math.round((steps.filter(s => s.status === 'completed').length / steps.length) * 100)}
                status={isRunning ? 'active' : 'normal'}
              />
            </div>
            
            <Steps
              current={currentStep}
              items={steps.map(s => ({
                title: s.title,
                status: s.status === 'running' ? 'process' : s.status === 'completed' ? 'finish' : 'wait',
                icon: getStepIcon(s),
              }))}
            />
          </Card>

          <Card title="执行详情" style={{ marginTop: 16 }}>
            <Collapse
              items={collapseItems}
              activeKey={steps.filter(s => s.status !== 'pending').map(s => s.key)}
            />
          </Card>
        </Content>
      </Layout>
    </Layout>
  )
}

export default AgentWorkspace