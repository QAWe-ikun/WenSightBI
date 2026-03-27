"""
数据库模型定义
"""

from datetime import datetime
from typing import Optional
from sqlalchemy import (
    Column, String, Integer, Boolean, DateTime, Text, JSON, ForeignKey, Enum as SQLEnum
)
from sqlalchemy.orm import relationship, DeclarativeBase
from enum import Enum


class Base(DeclarativeBase):
    """SQLAlchemy基类"""
    pass


class UserRole(str, Enum):
    """用户角色"""
    EXECUTIVE = "executive"  # 高层管理
    MANAGER = "manager"       # 中层管理
    SUPERVISOR = "supervisor" # 业务主管
    ANALYST = "analyst"       # 数据分析师
    IT = "it"                 # IT人员


class AuditStatus(str, Enum):
    """审核状态"""
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class AuditType(str, Enum):
    """审核类型"""
    QUERY = "query"               # 查询审核
    DATASOURCE = "datasource"     # 数据源审核
    MODEL = "model"               # 建模审核
    ETL = "etl"                   # ETL审核
    VISUALIZATION = "visualization"  # 可视化审核
    EXPORT = "export"             # 导出审核
    PERMISSION = "permission"     # 权限审核


class User(Base):
    """用户表"""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String(50), unique=True, nullable=False, index=True)
    email = Column(String(100), unique=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role = Column(SQLEnum(UserRole), nullable=False, default=UserRole.ANALYST)
    department = Column(String(100))
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # 关系
    audits = relationship("AuditRecord", back_populates="auditor", foreign_keys="AuditRecord.auditor_id")
    performances = relationship("PerformanceRecord", back_populates="user")
    query_histories = relationship("QueryHistory", back_populates="user")

    def __repr__(self):
        return f"<User(id={self.id}, username='{self.username}', role={self.role})>"


class DataSource(Base):
    """数据源表"""
    __tablename__ = "datasources"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False)
    type = Column(String(50), nullable=False)  # postgresql, mysql, clickhouse, etc.
    description = Column(Text)
    config = Column(JSON)  # 连接配置（加密存储）
    schema_info = Column(JSON)  # Schema信息缓存
    is_active = Column(Boolean, default=True)
    created_by = Column(Integer, ForeignKey("users.id"))
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f"<DataSource(id={self.id}, name='{self.name}', type='{self.type}')>"


class AuditRecord(Base):
    """审核记录表"""
    __tablename__ = "audit_records"

    id = Column(Integer, primary_key=True, autoincrement=True)
    audit_type = Column(SQLEnum(AuditType), nullable=False)
    status = Column(SQLEnum(AuditStatus), nullable=False, default=AuditStatus.PENDING)
    
    # 申请信息
    applicant_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    title = Column(String(200), nullable=False)
    description = Column(Text)
    request_data = Column(JSON)  # 请求数据
    
    # 审核信息
    auditor_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    audit_comment = Column(Text)
    audit_at = Column(DateTime)
    
    # 绩效积分
    performance_points = Column(Integer, default=0)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # 关系
    auditor = relationship("User", back_populates="audits", foreign_keys=[auditor_id])

    def __repr__(self):
        return f"<AuditRecord(id={self.id}, type={self.audit_type}, status={self.status})>"


class PerformanceRecord(Base):
    """绩效记录表"""
    __tablename__ = "performance_records"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # 绩效指标
    total_audits = Column(Integer, default=0)  # 总审核数
    approved_audits = Column(Integer, default=0)  # 通过审核数
    rejected_audits = Column(Integer, default=0)  # 拒绝审核数
    avg_response_time = Column(Integer, default=0)  # 平均响应时间（秒）
    performance_score = Column(Integer, default=0)  # 绩效分数
    
    # 时间周期
    period = Column(String(20))  # 2024-01, 2024-Q1, 2024
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # 关系
    user = relationship("User", back_populates="performances")

    def __repr__(self):
        return f"<PerformanceRecord(id={self.id}, user_id={self.user_id}, score={self.performance_score})>"


class QueryHistory(Base):
    """查询历史表"""
    __tablename__ = "query_histories"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    datasource_id = Column(Integer, ForeignKey("datasources.id"))
    
    # 查询信息
    natural_query = Column(Text)  # 自然语言查询
    sql_query = Column(Text)      # 生成的SQL
    query_result = Column(JSON)   # 查询结果（缓存）
    
    # 执行信息
    execution_time = Column(Integer)  # 执行时间（毫秒）
    rows_affected = Column(Integer)
    status = Column(String(20))  # success, failed
    error_message = Column(Text)
    
    created_at = Column(DateTime, default=datetime.utcnow)

    # 关系
    user = relationship("User", back_populates="query_histories")

    def __repr__(self):
        return f"<QueryHistory(id={self.id}, user_id={self.user_id})>"


class SkillRegistry(Base):
    """Skill注册表"""
    __tablename__ = "skill_registry"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), unique=True, nullable=False)
    description = Column(Text)
    category = Column(String(50))
    version = Column(String(20))
    config = Column(JSON)  # Skill配置
    is_enabled = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f"<SkillRegistry(id={self.id}, name='{self.name}')>"


class AgentSession(Base):
    """Agent会话表"""
    __tablename__ = "agent_sessions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    session_id = Column(String(100), unique=True, nullable=False)
    
    # 会话信息
    messages = Column(JSON)  # 对话历史
    context = Column(JSON)   # 上下文
    status = Column(String(20), default="active")  # active, closed
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f"<AgentSession(id={self.id}, session_id='{self.session_id}')>"


class ETLJobRecord(Base):
    """ETL作业记录表"""
    __tablename__ = "etl_job_records"

    id = Column(Integer, primary_key=True, autoincrement=True)
    job_id = Column(String(100), nullable=False)
    job_name = Column(String(200))
    
    # 执行信息
    status = Column(String(20))  # pending, running, success, failed
    start_time = Column(DateTime)
    end_time = Column(DateTime)
    duration = Column(Integer)  # 秒
    records_processed = Column(Integer, default=0)
    error_message = Column(Text)
    logs = Column(JSON)  # 执行日志
    
    created_at = Column(DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<ETLJobRecord(id={self.id}, job_id='{self.job_id}', status='{self.status}')>"


class MetadataTable(Base):
    """元数据表（数据仓库表元数据）"""
    __tablename__ = "metadata_tables"

    id = Column(Integer, primary_key=True, autoincrement=True)
    schema_name = Column(String(100), default="public")
    table_name = Column(String(100), nullable=False)
    display_name = Column(String(200))
    description = Column(Text)
    table_type = Column(String(20))  # dimension, fact, aggregate, staging
    columns = Column(JSON)  # 列元数据
    primary_key = Column(JSON)
    foreign_keys = Column(JSON)
    tags = Column(JSON)
    owner = Column(String(100))
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f"<MetadataTable(id={self.id}, table_name='{self.table_name}')>"


class MetricDefinition(Base):
    """指标定义表"""
    __tablename__ = "metric_definitions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    metric_id = Column(String(100), unique=True, nullable=False)
    name = Column(String(200), nullable=False)
    display_name = Column(String(200))
    description = Column(Text)
    metric_type = Column(String(20))  # atomic, derived, composite
    calculation = Column(Text)  # SQL表达式或公式
    dimensions = Column(JSON)  # 可用维度
    filters = Column(JSON)  # 默认过滤条件
    data_source = Column(String(200))
    owner = Column(String(100))
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f"<MetricDefinition(id={self.id}, metric_id='{self.metric_id}')>"