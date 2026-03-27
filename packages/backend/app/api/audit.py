"""
审核API路由
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
from enum import Enum

from app.core.database import get_db
from app.models.models import AuditRecord, AuditStatus, AuditType
from app.api.auth import get_current_user_id

router = APIRouter()


class AuditTypeFilter(str, Enum):
    ALL = "all"
    QUERY = "query"
    DATASOURCE = "datasource"
    MODEL = "model"
    ETL = "etl"
    VISUALIZATION = "visualization"
    EXPORT = "export"
    PERMISSION = "permission"


class AuditRecordResponse(BaseModel):
    id: int
    audit_type: str
    status: str
    title: str
    description: Optional[str]
    applicant_id: int
    auditor_id: Optional[int]
    created_at: datetime
    audit_at: Optional[datetime]

    class Config:
        from_attributes = True


class ApproveRequest(BaseModel):
    comment: Optional[str] = None


class RejectRequest(BaseModel):
    reason: str


@router.get("/pending")
async def get_pending_audits(
    type: Optional[AuditTypeFilter] = AuditTypeFilter.ALL,
    db: AsyncSession = Depends(get_db),
    user_id: int = Depends(get_current_user_id)
):
    """获取待审核列表"""
    query = select(AuditRecord).where(AuditRecord.status == AuditStatus.PENDING)
    
    if type != AuditTypeFilter.ALL:
        query = query.where(AuditRecord.audit_type == AuditType(type.value))
    
    query = query.order_by(AuditRecord.created_at.desc()).limit(50)
    
    result = await db.execute(query)
    audits = result.scalars().all()
    
    return {
        "audits": [
            AuditRecordResponse(
                id=a.id,
                audit_type=a.audit_type.value,
                status=a.status.value,
                title=a.title,
                description=a.description,
                applicant_id=a.applicant_id,
                auditor_id=a.auditor_id,
                created_at=a.created_at,
                audit_at=a.audit_at
            ) for a in audits
        ],
        "total": len(audits)
    }


@router.get("/history")
async def get_audit_history(
    status: Optional[str] = None,
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
    user_id: int = Depends(get_current_user_id)
):
    """获取审核历史"""
    query = select(AuditRecord)
    
    if status:
        query = query.where(AuditRecord.status == AuditStatus(status))
    
    query = query.order_by(AuditRecord.created_at.desc()).limit(limit)
    
    result = await db.execute(query)
    audits = result.scalars().all()
    
    return {
        "audits": [
            AuditRecordResponse(
                id=a.id,
                audit_type=a.audit_type.value,
                status=a.status.value,
                title=a.title,
                description=a.description,
                applicant_id=a.applicant_id,
                auditor_id=a.auditor_id,
                created_at=a.created_at,
                audit_at=a.audit_at
            ) for a in audits
        ],
        "total": len(audits)
    }


@router.post("/{audit_id}/approve")
async def approve_audit(
    audit_id: int,
    request: ApproveRequest,
    db: AsyncSession = Depends(get_db),
    user_id: int = Depends(get_current_user_id)
):
    """通过审核"""
    result = await db.execute(
        select(AuditRecord).where(AuditRecord.id == audit_id)
    )
    audit = result.scalar_one_or_none()
    
    if not audit:
        raise HTTPException(status_code=404, detail="审核记录不存在")
    
    if audit.status != AuditStatus.PENDING:
        raise HTTPException(status_code=400, detail="该审核已处理")
    
    audit.status = AuditStatus.APPROVED
    audit.auditor_id = user_id
    audit.audit_comment = request.comment
    audit.audit_at = datetime.utcnow()
    audit.performance_points = 10  # 审核通过获得积分
    
    await db.commit()
    
    return {"message": "审核通过", "audit_id": audit_id}


@router.post("/{audit_id}/reject")
async def reject_audit(
    audit_id: int,
    request: RejectRequest,
    db: AsyncSession = Depends(get_db),
    user_id: int = Depends(get_current_user_id)
):
    """拒绝审核"""
    result = await db.execute(
        select(AuditRecord).where(AuditRecord.id == audit_id)
    )
    audit = result.scalar_one_or_none()
    
    if not audit:
        raise HTTPException(status_code=404, detail="审核记录不存在")
    
    if audit.status != AuditStatus.PENDING:
        raise HTTPException(status_code=400, detail="该审核已处理")
    
    audit.status = AuditStatus.REJECTED
    audit.auditor_id = user_id
    audit.audit_comment = request.reason
    audit.audit_at = datetime.utcnow()
    audit.performance_points = 5  # 审核拒绝获得较少积分
    
    await db.commit()
    
    return {"message": "审核已拒绝", "audit_id": audit_id}


@router.get("/stats")
async def get_audit_stats(
    db: AsyncSession = Depends(get_db),
    user_id: int = Depends(get_current_user_id)
):
    """获取审核统计"""
    # 总数统计
    total_result = await db.execute(
        select(func.count(AuditRecord.id))
    )
    total = total_result.scalar()
    
    # 待审核数
    pending_result = await db.execute(
        select(func.count(AuditRecord.id)).where(AuditRecord.status == AuditStatus.PENDING)
    )
    pending = pending_result.scalar()
    
    # 已通过数
    approved_result = await db.execute(
        select(func.count(AuditRecord.id)).where(AuditRecord.status == AuditStatus.APPROVED)
    )
    approved = approved_result.scalar()
    
    # 已拒绝数
    rejected_result = await db.execute(
        select(func.count(AuditRecord.id)).where(AuditRecord.status == AuditStatus.REJECTED)
    )
    rejected = rejected_result.scalar()
    
    return {
        "total": total,
        "pending": pending,
        "approved": approved,
        "rejected": rejected
    }