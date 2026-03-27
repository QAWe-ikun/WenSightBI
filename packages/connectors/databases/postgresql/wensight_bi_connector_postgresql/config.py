"""
PostgreSQL连接器配置
"""

from typing import Optional
from pydantic import Field
from wensight_bi_core.connector.base import ConnectorConfig, ConnectorType


class PostgreSQLConfig(ConnectorConfig):
    """PostgreSQL连接器配置"""
    
    type: ConnectorType = ConnectorType.POSTGRESQL
    
    # PostgreSQL特定配置
    host: str = Field(default="localhost", description="主机地址")
    port: int = Field(default=5432, description="端口")
    database: str = Field(..., description="数据库名")
    username: str = Field(default="postgres", description="用户名")
    password: str = Field(default="", description="密码")
    
    # 连接池配置
    pool_size: int = Field(default=5, description="连接池大小")
    max_overflow: int = Field(default=10, description="最大溢出连接数")
    pool_timeout: int = Field(default=30, description="连接池超时(秒)")
    
    # SSL配置
    ssl_mode: str = Field(default="prefer", description="SSL模式: disable/prefer/require")
    ssl_cert: Optional[str] = Field(default=None, description="SSL证书路径")
    ssl_key: Optional[str] = Field(default=None, description="SSL密钥路径")
    ssl_root_cert: Optional[str] = Field(default=None, description="SSL根证书路径")
    
    @property
    def connection_url(self) -> str:
        """生成连接URL"""
        return f"postgresql://{self.username}:{self.password}@{self.host}:{self.port}/{self.database}"
    
    @property
    def async_connection_url(self) -> str:
        """生成异步连接URL"""
        return f"postgresql+asyncpg://{self.username}:{self.password}@{self.host}:{self.port}/{self.database}"