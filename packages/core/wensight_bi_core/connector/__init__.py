"""
连接器模块 - 统一的数据源连接抽象
"""

from wensight_bi_core.connector.base import (
    BaseConnector,
    ConnectorConfig,
    ConnectorType,
    ConnectionStatus,
    TableInfo,
    ColumnInfo,
    QueryResult,
)
from wensight_bi_core.connector.manager import (
    ConnectorManager,
    register_connector,
)

__all__ = [
    "BaseConnector",
    "ConnectorConfig",
    "ConnectorType",
    "ConnectionStatus",
    "TableInfo",
    "ColumnInfo",
    "QueryResult",
    "ConnectorManager",
    "register_connector",
]