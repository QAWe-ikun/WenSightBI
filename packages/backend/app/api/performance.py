"""
绩效API路由
"""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime

from app.core.database import get_db
from app.models.models import PerformanceRecord, User
from app.api.auth import get_current_user_id

router = APIRouter()


class PerformanceSummary(BaseModel):
    total_audits: int
    approved_audits: int
    rejected_audits: int
    avg_response_time: int
    performance_score: int
    ranking: int


class PerformanceRecordResponse(BaseModel):
    id: int
    user_id: int
    username: str
    total_audits: int
    approved_audits: int
    rejected_audits: int
    performance_score: int
    period: str

    class Config:
        from_attributes = True


@router.get("/summary")
async def get_performance_summary(
    period: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    user_id: int = Depends(get_current_user_id)
):
    """获取绩效统计"""
    # 获取用户绩效记录
    result = await db.execute(
        select(PerformanceRecord).where(PerformanceRecord.user_id == user_id)
    )
    records = result.scalars().all()
    
    if not records:
        return {
            "total_audits": 0,
            "approved_audits": 0,
            "rejected_audits": 0,
            "avg_response_time": 0,
            "performance_score": 0,
            "ranking": 0
        }
    
    # 汇总统计
    total_audits = sum(r.total_audits for r in records)
    approved_audits = sum(r.approved_audits for r in records)
    rejected_audits = sum(r.rejected_audits for r in records)
    avg_score = sum(r.performance_score for r in records) // len(records) if records else 0
    
    # 计算排名
    ranking_result = await db.execute(
        select(func.count(PerformanceRecord.user_id)).where(
            PerformanceRecord.performance_score > avg_score
        )
    )
    ranking = (ranking_result.scalar() or 0) + 1
    
    return {
        "total_audits": total_audits,
        "approved_audits": approved_audits,
        "rejected_audits": rejected_audits,
        "avg_response_time": records[0].avg_response_time if records else 0,
        "performance_score": avg_score,
        "ranking": ranking
    }


@router.get("/my")
async def get_my_performance(
    db: AsyncSession = Depends(get_db),
    user_id: int = Depends(get_current_user_id)
):
    """获取我的绩效详情"""
    result = await db.execute(
        select(PerformanceRecord).where(PerformanceRecord.user_id == user_id)
        .order_by(PerformanceRecord.period.desc())
        .limit(12)
    )
    records = result.scalars().all()
    
    return {
        "records": [
            {
                "period": r.period,
                "total_audits": r.total_audits,
                "approved_audits": r.approved_audits,
                "rejected_audits": r.rejected_audits,
                "performance_score": r.performance_score
            } for r in records
        ]
    }


@router.get("/ranking")
async def get_ranking(
    department: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    user_id: int = Depends(get_current_user_id)
):
    """获取绩效排名"""
    # 关联用户表查询
    query = select(
        User.id,
        User.username,
        User.department,
        func.sum(PerformanceRecord.performance_score).label("total_score")
    ).join(PerformanceRecord).group_by(User.id)
    
    if department:
        query = query.where(User.department == department)
    
    query = query.order_by(func.sum(PerformanceRecord.performance_score).desc()).limit(20)
    
    result = await db.execute(query)
    rankings = result.all()
    
    return {
        "rankings": [
            {
                "rank": i + 1,
                "user_id": r.id,
                "username": r.username,
                "department": r.department,
                "score": r.total_score or 0
            } for i, r in enumerate(rankings)
        ]
    }