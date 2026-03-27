import { ReactNode } from 'react'
import { Link, useLocation } from 'react-router-dom'
import { useAuthStore } from '@/stores/authStore'
import {
  LayoutDashboard,
  Database,
  FileSearch,
  BarChart3,
  Settings,
  LogOut,
  User,
  Shield,
  Bot,
} from 'lucide-react'

interface LayoutProps {
  children: ReactNode
}

const navItems = {
  executive: [
    { path: '/executive', label: '仪表板', icon: LayoutDashboard },
    { path: '/visualization', label: '可视化中心', icon: BarChart3 },
  ],
  manager: [
    { path: '/manager', label: '仪表板', icon: LayoutDashboard },
    { path: '/visualization', label: '可视化中心', icon: BarChart3 },
  ],
  supervisor: [
    { path: '/supervisor', label: '仪表板', icon: LayoutDashboard },
    { path: '/visualization', label: '可视化中心', icon: BarChart3 },
  ],
  analyst: [
    { path: '/analyst', label: '工作台', icon: FileSearch },
    { path: '/visualization', label: '可视化中心', icon: BarChart3 },
  ],
  it: [
    { path: '/it', label: '工作台', icon: Settings },
    { path: '/it/audit', label: '审核中心', icon: Shield },
    { path: '/it/agent', label: 'Agent工作台', icon: Bot },
    { path: '/datasource', label: '数据源管理', icon: Database },
  ],
}

const roleLabels = {
  executive: '高层管理',
  manager: '中层管理',
  supervisor: '业务主管',
  analyst: '数据分析师',
  it: 'IT人员',
}

export function Layout({ children }: LayoutProps) {
  const location = useLocation()
  const { user, logout } = useAuthStore()

  const items = user ? navItems[user.role] || [] : []

  return (
    <div className="min-h-screen flex">
      {/* 侧边栏 */}
      <aside className="w-64 bg-gray-900 text-white flex flex-col">
        {/* Logo */}
        <div className="p-4 border-b border-gray-800">
          <h1 className="text-xl font-bold">WenSight BI</h1>
          <p className="text-xs text-gray-400 mt-1">Agent赋能的企业级BI</p>
        </div>

        {/* 导航菜单 */}
        <nav className="flex-1 p-4">
          <ul className="space-y-2">
            {items.map((item) => {
              const Icon = item.icon
              const isActive = location.pathname === item.path
              return (
                <li key={item.path}>
                  <Link
                    to={item.path}
                    className={`flex items-center gap-3 px-3 py-2 rounded-lg transition-colors ${
                      isActive
                        ? 'bg-primary-600 text-white'
                        : 'text-gray-300 hover:bg-gray-800'
                    }`}
                  >
                    <Icon size={20} />
                    <span>{item.label}</span>
                  </Link>
                </li>
              )
            })}
          </ul>
        </nav>

        {/* 用户信息 */}
        <div className="p-4 border-t border-gray-800">
          <div className="flex items-center gap-3 mb-3">
            <div className="w-10 h-10 bg-primary-600 rounded-full flex items-center justify-center">
              <User size={20} />
            </div>
            <div>
              <p className="font-medium">{user?.username}</p>
              <p className="text-xs text-gray-400">
                {user?.role && roleLabels[user.role]}
              </p>
            </div>
          </div>
          <button
            onClick={logout}
            className="flex items-center gap-2 text-gray-400 hover:text-white transition-colors w-full px-3 py-2 rounded-lg hover:bg-gray-800"
          >
            <LogOut size={18} />
            <span>退出登录</span>
          </button>
        </div>
      </aside>

      {/* 主内容区 */}
      <main className="flex-1 overflow-auto">
        <div className="p-6">{children}</div>
      </main>
    </div>
  )
}