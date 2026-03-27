import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import { Layout } from 'antd'
import LoginPage from './pages/auth/LoginPage'
import ExecutiveDashboard from './pages/executive/ExecutiveDashboard'
import ManagerDashboard from './pages/manager/ManagerDashboard'
import SupervisorDashboard from './pages/supervisor/SupervisorDashboard'
import AnalystWorkspace from './pages/analyst/AnalystWorkspace'
import ITWorkspace from './pages/it/ITWorkspace'
import AuditCenter from './pages/it/AuditCenter'
import AgentWorkspace from './pages/it/AgentWorkspace'
import VisualizationCenter from './pages/visualization/VisualizationCenter'
import './App.css'

function App() {
  return (
    <BrowserRouter>
      <Routes>
        {/* 认证路由 */}
        <Route path="/login" element={<LoginPage />} />
        
        {/* 高层管理 */}
        <Route path="/executive/*" element={<ExecutiveDashboard />} />
        
        {/* 中层管理 */}
        <Route path="/manager/*" element={<ManagerDashboard />} />
        
        {/* 业务主管 */}
        <Route path="/supervisor/*" element={<SupervisorDashboard />} />
        
        {/* 数据分析师 */}
        <Route path="/analyst/*" element={<AnalystWorkspace />} />
        
        {/* IT人员 */}
        <Route path="/it/workspace" element={<ITWorkspace />} />
        <Route path="/it/audit" element={<AuditCenter />} />
        <Route path="/it/agent" element={<AgentWorkspace />} />
        
        {/* 可视化中心 */}
        <Route path="/visualization/*" element={<VisualizationCenter />} />
        
        {/* 默认路由 */}
        <Route path="/" element={<Navigate to="/login" replace />} />
      </Routes>
    </BrowserRouter>
  )
}

export default App