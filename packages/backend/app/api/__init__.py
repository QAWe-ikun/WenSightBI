"""
API路由导出
"""

from app.api import auth, query, audit, agent, performance, datasource

__all__ = [
    "auth",
    "query",
    "audit",
    "agent",
    "performance",
    "datasource",
]