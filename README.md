# WenSightBI

<div align="center">

**Agent赋能的企业级BI解决方案**

[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/)
[![TypeScript](https://img.shields.io/badge/typescript-5.0+-blue.svg)](https://www.typescriptlang.org/)

</div>

---

## 📖 项目简介

WenSightBI 是一个**Agent赋能的企业级BI解决方案**，支持多角色前端界面、Agent智能查询生成、IT审核工作流、绩效追踪、插件化数据源连接器、完整数据仓库层。

### 核心特性

- 🤖 **Agent智能分析** - 基于GPT-4的自然语言查询和智能分析
- 👥 **多角色界面** - 高层管理、中层管理、业务主管、数据分析师、IT人员
- ✅ **IT审核工作流** - 所有查询需求需IT人员审核，审核工作计入绩效
- 📊 **完整数据仓库** - 维度建模、ETL调度、指标管理、元数据管理
- 🔌 **插件化连接器** - 支持PostgreSQL、MySQL、ClickHouse等多种数据源
- 🎯 **绩效追踪** - IT人员审核绩效统计和排名

---

## 🏗️ 系统架构

```
┌─────────────────────────────────────────────────────────────────┐
│                        前端展示层                                │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌────────┐│
│  │高层管理  │ │中层管理  │ │业务主管  │ │数据分析师│ │IT人员  ││
│  └──────────┘ └──────────┘ └──────────┘ └──────────┘ └────────┘│
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                        Agent工作台                               │
│  ┌─────────────────────────────────────────────────────────────┐│
│  │  需求理解 → 数据源探索 → 建模设计 → ETL生成 → 可视化生成   ││
│  └─────────────────────────────────────────────────────────────┘│
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                        审核工作流                                │
│  ┌─────────────┐    ┌─────────────┐    ┌─────────────┐         │
│  │ 提交需求    │ →  │ IT审核      │ →  │ 执行/拒绝   │         │
│  └─────────────┘    └─────────────┘    └─────────────┘         │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                        数据仓库层                                │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐          │
│  │元数据管理│ │ETL调度   │ │指标管理  │ │数据血缘  │          │
│  └──────────┘ └──────────┘ └──────────┘ └──────────┘          │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                        数据源层                                  │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐          │
│  │PostgreSQL│ │ MySQL    │ │ClickHouse│ │ 更多...  │          │
│  └──────────┘ └──────────┘ └──────────┘ └──────────┘          │
└─────────────────────────────────────────────────────────────────┘
```

---

## 🚀 快速开始

### 环境要求

- Python 3.11+
- Node.js 20+
- Docker & Docker Compose
- PostgreSQL 15+

### 使用Docker启动（推荐）

```bash
# 克隆项目
git clone https://github.com/your-org/WenSightBI.git
cd WenSightBI

# 启动所有服务
docker-compose up -d

# 查看服务状态
docker-compose ps
```

服务地址：
- 前端: http://localhost:3000
- 后端API: http://localhost:8000
- API文档: http://localhost:8000/docs

### 手动启动

#### 后端

```bash
cd packages/backend

# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate  # Windows

# 安装依赖
pip install -e ../../packages/core
pip install -e .

# 启动服务
uvicorn app.main:app --reload --port 8000
```

#### 前端

```bash
cd frontend

# 安装依赖
npm install

# 启动开发服务器
npm run dev
```

---

## 📁 项目结构

```
WenSightBI/
├── frontend/                    # 前端项目
│   ├── src/
│   │   ├── api/                # API客户端
│   │   ├── components/         # 组件
│   │   ├── pages/              # 页面
│   │   ├── providers/          # Provider
│   │   └── stores/             # 状态管理
│   └── package.json
│
├── packages/
│   ├── backend/                 # 后端服务
│   │   ├── app/
│   │   │   ├── api/            # API路由
│   │   │   ├── core/           # 核心配置
│   │   │   └── models/         # 数据模型
│   │   └── pyproject.toml
│   │
│   ├── core/                    # 核心包
│   │   └── wensight_bi_core/
│   │       ├── skill/          # Skill抽象层
│   │       ├── connector/      # 连接器基类
│   │       ├── adapters/       # 框架适配器
│   │       ├── harness/        # Agent引擎
│   │       └── warehouse/      # 数据仓库引擎
│   │
│   ├── connectors/              # 数据源连接器
│   │   └── databases/
│   │       └── postgresql/
│   │
│   └── skills/                  # Agent Skills
│       ├── requirement/         # 需求理解
│       ├── datasource/          # 数据源探索
│       ├── modeling/            # 建模设计
│       ├── etl/                 # ETL生成
│       ├── visualization/       # 可视化生成
│       └── query/               # SQL生成
│
├── docker-compose.yml
└── README.md
```

---

## 👤 用户角色

| 角色 | 权限 | 主要功能 |
|------|------|----------|
| 高层管理 | 查看仪表板、可视化中心 | 战略决策支持 |
| 中层管理 | 查看仪表板、可视化中心 | 部门绩效监控 |
| 业务主管 | 查看仪表板、可视化中心 | 业务指标追踪 |
| 数据分析师 | 提交查询需求、可视化中心 | 数据分析、报表制作 |
| IT人员 | 审核中心、Agent工作台、数据源管理 | 审核、配置、维护 |

---

## 🔐 测试账号

| 用户名 | 密码 | 角色 |
|--------|------|------|
| admin | admin123 | IT人员 |
| manager | manager123 | 中层管理 |
| analyst | analyst123 | 数据分析师 |
| executive | executive123 | 高层管理 |
| supervisor | supervisor123 | 业务主管 |

---

## 🛠️ 技术栈

### 前端
- React 18 + TypeScript
- Vite
- Tailwind CSS
- React Router
- TanStack Query
- ECharts
- Zustand

### 后端
- Python 3.11+
- FastAPI
- SQLAlchemy 2.0
- PostgreSQL
- Redis
- ClickHouse

### AI/Agent
- OpenAI GPT-4
- LangChain
- LlamaIndex
- Semantic Kernel

---

## 📝 开发指南

### 添加新的Skill

```python
from wensight_bi_core.skill.base import BaseSkill, SkillResult, SkillMetadata, SkillCategory, RiskLevel

class MyCustomSkill(BaseSkill):
    def __init__(self):
        metadata = SkillMetadata(
            name="my_custom_skill",
            description="自定义Skill描述",
            category=SkillCategory.CUSTOM,
            risk_level=RiskLevel.LOW,
            requires_approval=True
        )
        super().__init__(metadata)
    
    async def execute(self, **kwargs) -> SkillResult:
        # 实现Skill逻辑
        return SkillResult(success=True, data={})
```

### 添加新的数据源连接器

```python
from wensight_bi_core.connector.base import BaseConnector, ConnectorConfig

class MyConnector(BaseConnector):
    async def connect(self) -> bool:
        # 实现连接逻辑
        pass
    
    async def execute_query(self, query: str) -> list[dict]:
        # 实现查询逻辑
        pass
```

---

## 📄 License

MIT License

---

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！