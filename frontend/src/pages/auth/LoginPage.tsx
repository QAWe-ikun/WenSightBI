import { useState } from 'react'
import { Form, Input, Button, Card, message, Select } from 'antd'
import { UserOutlined, LockOutlined } from '@ant-design/icons'
import { useNavigate } from 'react-router-dom'
import './LoginPage.css'

interface LoginForm {
  username: string
  password: string
  role: string
}

const LoginPage = () => {
  const [loading, setLoading] = useState(false)
  const navigate = useNavigate()

  const roleRedirects: Record<string, string> = {
    executive: '/executive',
    manager: '/manager',
    supervisor: '/supervisor',
    analyst: '/analyst',
    it: '/it/workspace',
  }

  const onFinish = async (values: LoginForm) => {
    setLoading(true)
    try {
      // TODO: 实际登录API调用
      console.log('Login values:', values)
      
      // 模拟登录成功
      message.success('登录成功')
      
      // 根据角色跳转
      const redirectPath = roleRedirects[values.role] || '/'
      navigate(redirectPath)
    } catch (error) {
      message.error('登录失败，请检查用户名和密码')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="login-container">
      <div className="login-background">
        <div className="login-content">
          <Card className="login-card">
            <div className="login-header">
              <h1>WenSightBI</h1>
              <p>Agent赋能的企业级BI解决方案</p>
            </div>
            
            <Form
              name="login"
              onFinish={onFinish}
              layout="vertical"
              initialValues={{ role: 'analyst' }}
            >
              <Form.Item
                name="username"
                rules={[{ required: true, message: '请输入用户名' }]}
              >
                <Input
                  prefix={<UserOutlined />}
                  placeholder="用户名"
                  size="large"
                />
              </Form.Item>

              <Form.Item
                name="password"
                rules={[{ required: true, message: '请输入密码' }]}
              >
                <Input.Password
                  prefix={<LockOutlined />}
                  placeholder="密码"
                  size="large"
                />
              </Form.Item>

              <Form.Item
                name="role"
                rules={[{ required: true, message: '请选择角色' }]}
              >
                <Select size="large" placeholder="选择角色">
                  <Select.Option value="executive">高层管理</Select.Option>
                  <Select.Option value="manager">中层管理</Select.Option>
                  <Select.Option value="supervisor">业务主管</Select.Option>
                  <Select.Option value="analyst">数据分析师</Select.Option>
                  <Select.Option value="it">IT人员</Select.Option>
                </Select>
              </Form.Item>

              <Form.Item>
                <Button
                  type="primary"
                  htmlType="submit"
                  size="large"
                  block
                  loading={loading}
                >
                  登录
                </Button>
              </Form.Item>
            </Form>

            <div className="login-footer">
              <p>© 2024 WenSightBI. All rights reserved.</p>
            </div>
          </Card>
        </div>
      </div>
    </div>
  )
}

export default LoginPage