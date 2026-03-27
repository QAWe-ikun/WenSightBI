"""
WenSightBI 后端主应用
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import logging

from app.core.config import settings
from app.core.database import engine, Base
from app.api import auth, query, audit, agent, performance, datasource, etl, modeling, metadata

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时
    logger.info("Starting WenSightBI Backend...")
    
    # 创建数据库表
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    yield
    
    # 关闭时
    logger.info("Shutting down WenSightBI Backend...")


# 创建FastAPI应用
app = FastAPI(
    title="WenSightBI API",
    description="Agent赋能的企业级BI解决方案",
    version="0.1.0",
    lifespan=lifespan,
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json"
)

# CORS配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(auth.router, prefix="/api/auth", tags=["认证"])
app.include_router(query.router, prefix="/api/query", tags=["查询"])
app.include_router(audit.router, prefix="/api/audit", tags=["审核"])
app.include_router(agent.router, prefix="/api/agent", tags=["Agent"])
app.include_router(performance.router, prefix="/api/performance", tags=["绩效"])
app.include_router(datasource.router, prefix="/api/datasource", tags=["数据源"])
app.include_router(etl.router, prefix="/api/etl", tags=["ETL"])
app.include_router(modeling.router, prefix="/api/modeling", tags=["建模"])
app.include_router(metadata.router, prefix="/api/metadata", tags=["元数据"])


@app.get("/health")
async def health_check():
    """健康检查"""
    return {"status": "healthy", "version": "0.1.0"}


@app.get("/")
async def root():
    """根路径"""
    return {
        "name": "WenSightBI API",
        "version": "0.1.0",
        "docs": "/api/docs"
    }