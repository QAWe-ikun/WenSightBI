"""
数据仓库引擎 - 核心模块
"""

from typing import Any, Optional
from pydantic import BaseModel, Field
from enum import Enum
from datetime import datetime


class TableType(str, Enum):
    """表类型"""
    DIMENSION = "dimension"  # 维度表
    FACT = "fact"           # 事实表
    AGGREGATE = "aggregate"  # 汇总表
    STAGING = "staging"     # 临时表
    SOURCE = "source"       # 源表


class ColumnType(str, Enum):
    """列类型"""
    DIMENSION = "dimension"  # 维度列
    MEASURE = "measure"     # 度量列
    KEY = "key"             # 键列
    ATTRIBUTE = "attribute"  # 属性列


class TableMetadata(BaseModel):
    """表元数据"""
    name: str
    display_name: str
    description: str
    table_type: TableType
    schema_name: str = "public"
    columns: list["ColumnMetadata"] = []
    primary_key: list[str] = []
    foreign_keys: list[dict[str, str]] = []
    indexes: list[str] = []
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
    tags: list[str] = []
    owner: str = "system"


class ColumnMetadata(BaseModel):
    """列元数据"""
    name: str
    display_name: str
    description: str
    data_type: str
    column_type: ColumnType
    is_nullable: bool = True
    is_primary_key: bool = False
    is_foreign_key: bool = False
    foreign_key_reference: Optional[str] = None
    default_value: Optional[Any] = None
    format: Optional[str] = None  # 日期格式、数字格式等
    tags: list[str] = []


class MetricDefinition(BaseModel):
    """指标定义"""
    id: str
    name: str
    display_name: str
    description: str
    metric_type: str  # atomic, derived, composite
    calculation: str  # SQL表达式或公式
    dimensions: list[str] = []  # 可用维度
    filters: list[dict[str, Any]] = []  # 默认过滤条件
    time_grain: list[str] = ["day", "week", "month", "quarter", "year"]
    data_source: str  # 数据源表
    owner: str = "system"
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)


class ETLJob(BaseModel):
    """ETL作业定义"""
    id: str
    name: str
    description: str
    source_tables: list[str]
    target_table: str
    etl_type: str  # full, incremental, realtime
    schedule: str  # cron表达式
    script_path: str
    dependencies: list[str] = []  # 依赖的其他ETL作业
    retry_count: int = 3
    retry_delay: int = 300  # 秒
    timeout: int = 3600  # 秒
    enabled: bool = True
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)


class DataLineage(BaseModel):
    """数据血缘"""
    id: str
    source_table: str
    source_column: str
    target_table: str
    target_column: str
    transformation: Optional[str] = None  # 转换逻辑
    job_id: Optional[str] = None  # 关联的ETL作业
    created_at: datetime = Field(default_factory=datetime.now)


# 更新forward reference
TableMetadata.model_rebuild()