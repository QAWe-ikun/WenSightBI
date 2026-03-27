import { apiClient } from '@/stores/authStore'

// 认证API
export const authApi = {
  login: async (username: string, password: string) => {
    const response = await apiClient.post('/api/auth/login', { username, password })
    return response.data
  },

  logout: async () => {
    const response = await apiClient.post('/api/auth/logout')
    return response.data
  },

  getCurrentUser: async () => {
    const response = await apiClient.get('/api/auth/me')
    return response.data
  },
}

// 查询API
export const queryApi = {
  executeQuery: async (query: string, datasourceId?: string) => {
    const response = await apiClient.post('/api/query/execute', { query, datasource_id: datasourceId })
    return response.data
  },

  getQueryHistory: async (limit = 20) => {
    const response = await apiClient.get('/api/query/history', { params: { limit } })
    return response.data
  },

  generateSQL: async (requirement: string) => {
    const response = await apiClient.post('/api/query/generate', { requirement })
    return response.data
  },
}

// 审核API
export const auditApi = {
  getPendingAudits: async (type?: string) => {
    const response = await apiClient.get('/api/audit/pending', { params: { type } })
    return response.data
  },

  approveAudit: async (auditId: string, comment?: string) => {
    const response = await apiClient.post(`/api/audit/${auditId}/approve`, { comment })
    return response.data
  },

  rejectAudit: async (auditId: string, reason: string) => {
    const response = await apiClient.post(`/api/audit/${auditId}/reject`, { reason })
    return response.data
  },

  getAuditHistory: async (params?: { status?: string; limit?: number }) => {
    const response = await apiClient.get('/api/audit/history', { params })
    return response.data
  },
}

// 绩效API
export const performanceApi = {
  getSummary: async (period?: string) => {
    const response = await apiClient.get('/api/performance/summary', { params: { period } })
    return response.data
  },

  getMyPerformance: async () => {
    const response = await apiClient.get('/api/performance/my')
    return response.data
  },

  getRanking: async (department?: string) => {
    const response = await apiClient.get('/api/performance/ranking', { params: { department } })
    return response.data
  },
}

// 数据源API
export const datasourceApi = {
  list: async () => {
    const response = await apiClient.get('/api/datasource/list')
    return response.data
  },

  get: async (id: string) => {
    const response = await apiClient.get(`/api/datasource/${id}`)
    return response.data
  },

  create: async (data: { name: string; type: string; config: Record<string, unknown> }) => {
    const response = await apiClient.post('/api/datasource', data)
    return response.data
  },

  test: async (id: string) => {
    const response = await apiClient.post(`/api/datasource/${id}/test`)
    return response.data
  },

  getSchema: async (id: string) => {
    const response = await apiClient.get(`/api/datasource/${id}/schema`)
    return response.data
  },
}

// Agent API
export const agentApi = {
  chat: async (message: string, context?: Record<string, unknown>) => {
    const response = await apiClient.post('/api/agent/chat', { message, context })
    return response.data
  },

  executeSkill: async (skillName: string, params: Record<string, unknown>) => {
    const response = await apiClient.post('/api/agent/skill/execute', { skill_name: skillName, params })
    return response.data
  },

  getAvailableSkills: async () => {
    const response = await apiClient.get('/api/agent/skills')
    return response.data
  },
}