"""
连接器基类 - 统一的数据源连接抽象
"""

from abc import ABC, abstractmethod
from typing import Any, Optional, AsyncIterator
from enum import Enum
from pydantic import BaseModel, Field
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class ConnectorType(str, Enum):
    """连接器类型"""
    # 数据库类型
    POSTGRESQL = "postgresql"
    MYSQL = "mysql"
    ORACLE = "oracle"
    SQLSERVER = "sqlserver"
    CLICKHOUSE = "clickhouse"
    ELASTICSEARCH = "elasticsearch"
    MONGODB = "mongodb"
    REDIS = "redis"
    # SaaS类型
    DINGTALK = "dingtalk"
    FEISHU = "feishu"
    HTTP = "http"


class ConnectionStatus(str, Enum):
    """连接状态"""
    DISCONNECTED = "disconnected"
    CONNECTING = "connecting"
    CONNECTED = "connected"
    ERROR = "error"


class ConnectorConfig(BaseModel):
    """连接器配置"""
    name: str = Field(..., description="连接器名称")
    type: ConnectorType = Field(..., description="连接器类型")
    description: Optional[str] = Field(default=None, description="描述")
    
    # 连接参数
    host: Optional[str] = Field(default=None, description="主机地址")
    port: Optional[int] = Field(default=None, description="端口")
    database: Optional[str] = Field(default=None, description="数据库名")
    username: Optional[str] = Field(default=None, description="用户名")
    password: Optional[str] = Field(default=None, description="密码")
    
    # 连接池配置
    pool_size: int = Field(default=5, description="连接池大小")
    max_overflow: int = Field(default=10, description="最大溢出连接数")
    pool_timeout: int = Field(default=30, description="连接池超时(秒)")
    
    # 其他配置
    extra: dict[str, Any] = Field(default_factory=dict, description="额外配置")
    
    # 安全配置
    ssl_enabled: bool = Field(default=False, description="是否启用SSL")
    ssl_cert: Optional[str] = Field(default=None, description="SSL证书路径")
    
    class Config:
        # 密码字段不显示在日志中
        json_schema_extra = {
            "password": {"write_only": True}
        }


class TableInfo(BaseModel):
    """表信息"""
    name: str = Field(..., description="表名")
    schema: Optional[str] = Field(default=None, description="Schema名")
    type: str = Field(default="table", description="类型: table/view")
    comment: Optional[str] = Field(default=None, description="注释")
    row_count: Optional[int] = Field(default=None, description="行数")
    columns: list["ColumnInfo"] = Field(default_factory=list, description="列信息")


class ColumnInfo(BaseModel):
    """列信息"""
    name: str = Field(..., description="列名")
    type: str = Field(..., description="数据类型")
    nullable: bool = Field(default=True, description="是否可空")
    default: Optional[Any] = Field(default=None, description="默认值")
    comment: Optional[str] = Field(default=None, description="注释")
    primary_key: bool = Field(default=False, description="是否主键")
    foreign_key: Optional[str] = Field(default=None, description="外键引用")


class QueryResult(BaseModel):
    """查询结果"""
    success: bool = Field(..., description="是否成功")
    columns: list[str] = Field(default_factory=list, description="列名列表")
    rows: list[dict[str, Any]] = Field(default_factory=list, description="数据行")
    row_count: int = Field(default=0, description="行数")
    affected_rows: Optional[int] = Field(default=None, description="影响行数")
    execution_time_ms: Optional[float] = Field(default=None, description="执行时间(毫秒)")
    error: Optional[str] = Field(default=None, description="错误信息")
    metadata: dict[str, Any] = Field(default_factory=dict, description="元数据")


class BaseConnector(ABC):
    """
    连接器基类
    
    所有数据源连接器的统一抽象，支持：
    - 数据库连接（PostgreSQL/MySQL/Oracle/SQLServer等）
    - SaaS API连接（钉钉/飞书等）
    - HTTP API连接
    """
    
    def __init__(self, config: ConnectorConfig):
        self._config = config
        self._connection = None
        self._status = ConnectionStatus.DISCONNECTED
        self._last_error: Optional[str] = None
        self._connected_at: Optional[datetime] = None
    
    @property
    def config(self) -> ConnectorConfig:
        """获取配置"""
        return self._config
    
    @property
    def name(self) -> str:
        """连接器名称"""
        return self._config.name
    
    @property
    def type(self) -> ConnectorType:
        """连接器类型"""
        return self._config.type
    
    @property
    def status(self) -> ConnectionStatus:
        """连接状态"""
        return self._status
    
    @property
    def is_connected(self) -> bool:
        """是否已连接"""
        return self._status == ConnectionStatus.CONNECTED
    
    @abstractmethod
    async def connect(self) -> bool:
        """
        建立连接
        
        Returns:
            是否连接成功
        """
        pass
    
    @abstractmethod
    async def disconnect(self) -> None:
        """断开连接"""
        pass
    
    @abstractmethod
    async def test_connection(self) -> tuple[bool, Optional[str]]:
        """
        测试连接
        
        Returns:
            (是否成功, 错误信息)
        """
        pass
    
    @abstractmethod
    async def execute_query(
        self, 
        query: str, 
        params: Optional[dict[str, Any]] = None
    ) -> QueryResult:
        """
        执行查询
        
        Args:
            query: 查询语句
            params: 参数
            
        Returns:
            查询结果
        """
        pass
    
    @abstractmethod
    async def execute_update(
        self, 
        query: str, 
        params: Optional[dict[str, Any]] = None
    ) -> QueryResult:
        """
        执行更新
        
        Args:
            query: 更新语句
            params: 参数
            
        Returns:
            执行结果
        """
        pass
    
    @abstractmethod
    async def get_tables(
        self, 
        schema: Optional[str] = None,
        include_views: bool = True
    ) -> list[TableInfo]:
        """
        获取表列表
        
        Args:
            schema: Schema名
            include_views: 是否包含视图
            
        Returns:
            表信息列表
        """
        pass
    
    @abstractmethod
    async def get_table_schema(
        self, 
        table_name: str,
        schema: Optional[str] = None
    ) -> TableInfo:
        """
        获取表结构
        
        Args:
            table_name: 表名
            schema: Schema名
            
        Returns:
            表信息
        """
        pass
    
    @abstractmethod
    async def get_table_preview(
        self,
        table_name: str,
        schema: Optional[str] = None,
        limit: int = 100
    ) -> QueryResult:
        """
        获取表数据预览
        
        Args:
            table_name: 表名
            schema: Schema名
            limit: 限制行数
            
        Returns:
            查询结果
        """
        pass
    
    async def execute_query_stream(
        self,
        query: str,
        params: Optional[dict[str, Any]] = None,
        batch_size: int = 1000
    ) -> AsyncIterator[list[dict[str, Any]]]:
        """
        流式查询（用于大数据量）
        
        Args:
            query: 查询语句
            params: 参数
            batch_size: 批次大小
            
        Yields:
            数据批次
        """
        # 默认实现：一次性查询后分批返回
        result = await self.execute_query(query, params)
        for i in range(0, len(result.rows), batch_size):
            yield result.rows[i:i + batch_size]
    
    async def __aenter__(self) -> "BaseConnector":
        """异步上下文管理器入口"""
        await self.connect()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        """异步上下文管理器出口"""
        await self.disconnect()
    
    def __repr__(self) -> str:
        return f"<Connector: {self.name} ({self.type.value}) [{self.status.value}]>"


# 更新前向引用
TableInfo.model_rebuild()