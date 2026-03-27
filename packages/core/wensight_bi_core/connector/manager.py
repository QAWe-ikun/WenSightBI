"""
连接器管理器 - 管理所有数据源连接器
"""

from typing import Optional, Type, Any
from pathlib import Path
import logging

from wensight_bi_core.connector.base import (
    BaseConnector,
    ConnectorConfig,
    ConnectorType,
    ConnectionStatus,
)

logger = logging.getLogger(__name__)


class ConnectorManager:
    """
    连接器管理器
    
    功能：
    - 注册和管理连接器
    - 连接池管理
    - 连接健康检查
    - 动态加载连接器
    """
    
    _instance: Optional["ConnectorManager"] = None
    
    # 注册的连接器类型
    _connector_classes: dict[ConnectorType, Type[BaseConnector]] = {}
    
    def __init__(self):
        self._connectors: dict[str, BaseConnector] = {}
        self._default_connector: Optional[str] = None
    
    @classmethod
    def get_instance(cls) -> "ConnectorManager":
        """获取单例实例"""
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance
    
    @classmethod
    def reset_instance(cls) -> None:
        """重置单例实例"""
        if cls._instance:
            # 断开所有连接
            for connector in cls._instance._connectors.values():
                if connector.is_connected:
                    import asyncio
                    asyncio.create_task(connector.disconnect())
            cls._instance = None
    
    @classmethod
    def register_connector_type(
        cls,
        connector_type: ConnectorType,
        connector_class: Type[BaseConnector]
    ) -> None:
        """
        注册连接器类型
        
        Args:
            connector_type: 连接器类型
            connector_class: 连接器类
        """
        cls._connector_classes[connector_type] = connector_class
        logger.info(f"Registered connector type: {connector_type.value}")
    
    def create_connector(
        self,
        config: ConnectorConfig,
        auto_connect: bool = False
    ) -> BaseConnector:
        """
        创建连接器
        
        Args:
            config: 连接器配置
            auto_connect: 是否自动连接
            
        Returns:
            连接器实例
        """
        connector_class = self._connector_classes.get(config.type)
        if not connector_class:
            raise ValueError(f"Unknown connector type: {config.type}")
        
        connector = connector_class(config)
        self._connectors[config.name] = connector
        
        if auto_connect:
            import asyncio
            asyncio.create_task(connector.connect())
        
        logger.info(f"Created connector: {config.name}")
        return connector
    
    def get_connector(self, name: Optional[str] = None) -> Optional[BaseConnector]:
        """
        获取连接器
        
        Args:
            name: 连接器名称（为空则返回默认）
            
        Returns:
            连接器实例
        """
        if name:
            return self._connectors.get(name)
        if self._default_connector:
            return self._connectors.get(self._default_connector)
        # 返回第一个可用的连接器
        if self._connectors:
            return next(iter(self._connectors.values()))
        return None
    
    def remove_connector(self, name: str) -> Optional[BaseConnector]:
        """
        移除连接器
        
        Args:
            name: 连接器名称
            
        Returns:
            被移除的连接器
        """
        connector = self._connectors.pop(name, None)
        if connector:
            import asyncio
            if connector.is_connected:
                asyncio.create_task(connector.disconnect())
            logger.info(f"Removed connector: {name}")
        return connector
    
    def set_default(self, name: str) -> None:
        """设置默认连接器"""
        if name not in self._connectors:
            raise ValueError(f"Connector not found: {name}")
        self._default_connector = name
        logger.info(f"Set default connector: {name}")
    
    def list_connectors(self) -> list[str]:
        """列出所有连接器名称"""
        return list(self._connectors.keys())
    
    def list_by_type(self, connector_type: ConnectorType) -> list[BaseConnector]:
        """按类型列出连接器"""
        return [
            c for c in self._connectors.values()
            if c.type == connector_type
        ]
    
    def list_by_status(self, status: ConnectionStatus) -> list[BaseConnector]:
        """按状态列出连接器"""
        return [
            c for c in self._connectors.values()
            if c.status == status
        ]
    
    async def health_check(self, name: Optional[str] = None) -> dict[str, Any]:
        """
        健康检查
        
        Args:
            name: 连接器名称（为空则检查所有）
            
        Returns:
            健康状态
        """
        connectors = [self._connectors[name]] if name else list(self._connectors.values())
        
        results = {}
        for connector in connectors:
            success, error = await connector.test_connection()
            results[connector.name] = {
                "type": connector.type.value,
                "status": connector.status.value,
                "healthy": success,
                "error": error,
                "connected_at": connector._connected_at.isoformat() if connector._connected_at else None
            }
        
        return results
    
    async def connect_all(self) -> dict[str, bool]:
        """连接所有连接器"""
        results = {}
        for name, connector in self._connectors.items():
            try:
                results[name] = await connector.connect()
            except Exception as e:
                logger.error(f"Failed to connect {name}: {e}")
                results[name] = False
        return results
    
    async def disconnect_all(self) -> None:
        """断开所有连接"""
        for connector in self._connectors.values():
            try:
                await connector.disconnect()
            except Exception as e:
                logger.error(f"Failed to disconnect {connector.name}: {e}")
    
    def load_from_config(self, config_path: Path) -> int:
        """
        从配置文件加载连接器
        
        Args:
            config_path: 配置文件路径
            
        Returns:
            加载的连接器数量
        """
        import yaml
        
        if not config_path.exists():
            logger.warning(f"Config file not found: {config_path}")
            return 0
        
        with open(config_path, "r", encoding="utf-8") as f:
            config_data = yaml.safe_load(f)
        
        count = 0
        for conn_config in config_data.get("connectors", []):
            try:
                config = ConnectorConfig(**conn_config)
                self.create_connector(config)
                count += 1
            except Exception as e:
                logger.error(f"Failed to load connector: {e}")
        
        # 设置默认连接器
        if config_data.get("default"):
            self.set_default(config_data["default"])
        
        return count
    
    def __len__(self) -> int:
        return len(self._connectors)
    
    def __contains__(self, name: str) -> bool:
        return name in self._connectors
    
    def __repr__(self) -> str:
        connected = sum(1 for c in self._connectors.values() if c.is_connected)
        return f"<ConnectorManager: {len(self._connectors)} connectors, {connected} connected>"


def register_connector(connector_type: ConnectorType):
    """
    连接器注册装饰器
    
    Usage:
        @register_connector(ConnectorType.POSTGRESQL)
        class PostgreSQLConnector(BaseConnector):
            ...
    """
    def decorator(cls: Type[BaseConnector]) -> Type[BaseConnector]:
        ConnectorManager.register_connector_type(connector_type, cls)
        return cls
    return decorator