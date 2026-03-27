"""
PostgreSQL连接器
"""

from wensight_bi_connector_postgresql.connector import PostgreSQLConnector
from wensight_bi_connector_postgresql.config import PostgreSQLConfig

__all__ = ["PostgreSQLConnector", "PostgreSQLConfig"]
__version__ = "0.1.0"