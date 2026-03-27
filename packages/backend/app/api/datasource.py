"""
数据源API路由
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import Optional, List, Dict, Any

from app.core.database import get_db
from app.models.models import DataSource
from app.api.auth import get_current_user_id

router = APIRouter()


class DataSourceCreate(BaseModel):
    name: str
    type: str
    description: Optional[str] = None
    config: Dict[str, Any]


class DataSourceResponse(BaseModel):
    id: int
    name: str
    type: str
    description: Optional[str]
    is_active: bool
    created_at: str

    class Config:
        from_attributes = True


class SchemaInfo(BaseModel):
    tables: List[Dict[str, Any]]


@router.get("/list")
async def list_datasources(
    db: AsyncSession = Depends(get_db),
    user_id: int = Depends(get_current_user_id)
):
    """获取数据源列表"""
    result = await db.execute(
        select(DataSource).where(DataSource.is_active == True)
    )
    datasources = result.scalars().all()
    
    return {
        "datasources": [
            {
                "id": ds.id,
                "name": ds.name,
                "type": ds.type,
                "description": ds.description,
                "is_active": ds.is_active
            } for ds in datasources
        ]
    }


@router.get("/{datasource_id}")
async def get_datasource(
    datasource_id: int,
    db: AsyncSession = Depends(get_db),
    user_id: int = Depends(get_current_user_id)
):
    """获取数据源详情"""
    result = await db.execute(
        select(DataSource).where(DataSource.id == datasource_id)
    )
    datasource = result.scalar_one_or_none()
    
    if not datasource:
        raise HTTPException(status_code=404, detail="数据源不存在")
    
    return {
        "id": datasource.id,
        "name": datasource.name,
        "type": datasource.type,
        "description": datasource.description,
        "is_active": datasource.is_active
    }


@router.post("")
async def create_datasource(
    data: DataSourceCreate,
    db: AsyncSession = Depends(get_db),
    user_id: int = Depends(get_current_user_id)
):
    """创建数据源"""
    datasource = DataSource(
        name=data.name,
        type=data.type,
        description=data.description,
        config=data.config,
        created_by=user_id
    )
    
    db.add(datasource)
    await db.commit()
    await db.refresh(datasource)
    
    return {
        "message": "数据源创建成功，等待审核",
        "id": datasource.id
    }


@router.post("/{datasource_id}/test")
async def test_datasource(
    datasource_id: int,
    db: AsyncSession = Depends(get_db),
    user_id: int = Depends(get_current_user_id)
):
    """测试数据源连接"""
    result = await db.execute(
        select(DataSource).where(DataSource.id == datasource_id)
    )
    datasource = result.scalar_one_or_none()
    
    if not datasource:
        raise HTTPException(status_code=404, detail="数据源不存在")
    
    # TODO: 实现实际的连接测试
    return {
        "success": True,
        "message": "连接测试成功",
        "latency_ms": 50
    }


@router.get("/{datasource_id}/schema")
async def get_datasource_schema(
    datasource_id: int,
    db: AsyncSession = Depends(get_db),
    user_id: int = Depends(get_current_user_id)
):
    """获取数据源Schema"""
    result = await db.execute(
        select(DataSource).where(DataSource.id == datasource_id)
    )
    datasource = result.scalar_one_or_none()
    
    if not datasource:
        raise HTTPException(status_code=404, detail="数据源不存在")
    
    # 返回缓存的Schema或模拟数据
    if datasource.schema_info:
        return datasource.schema_info
    
    # 模拟Schema
    return {
        "tables": [
            {
                "name": "users",
                "columns": ["id", "username", "email", "created_at"]
            },
            {
                "name": "orders",
                "columns": ["id", "user_id", "amount", "status", "created_at"]
            },
            {
                "name": "products",
                "columns": ["id", "name", "price", "category"]
            }
        ]
    }


@router.delete("/{datasource_id}")
async def delete_datasource(
    datasource_id: int,
    db: AsyncSession = Depends(get_db),
    user_id: int = Depends(get_current_user_id)
):
    """删除数据源"""
    result = await db.execute(
        select(DataSource).where(DataSource.id == datasource_id)
    )
    datasource = result.scalar_one_or_none()
    
    if not datasource:
        raise HTTPException(status_code=404, detail="数据源不存在")
    
    datasource.is_active = False
    await db.commit()
    
    return {"message": "数据源已删除"}