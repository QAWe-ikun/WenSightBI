"""
PostgreSQL连接器实现
"""

import time
import logging
from typing import Any, Optional, AsyncIterator
import asyncio

from wensight_bi_core.connector.base import (
    BaseConnector,
    TableInfo,
    ColumnInfo,
    QueryResult,
    ConnectionStatus,
)
from wensight_bi_core.connector.manager import register_connector, ConnectorType
from wensight_bi_connector_postgresql.config import PostgreSQLConfig

logger = logging.getLogger(__name__)


@register_connector(ConnectorType.POSTGRESQL)
class PostgreSQLConnector(BaseConnector):
    """
    PostgreSQL连接器
    
    功能：
    - 数据库连接管理
    - 查询执行
    - Schema探索
    - 数据预览
    """
    
    def __init__(self, config: PostgreSQLConfig):
        super().__init__(config)
        self._pool = None
        self._async_pool = None
    
    @property
    def config(self) -> PostgreSQLConfig:
        return self._config  # type: ignore
    
    async def connect(self) -> bool:
        """建立连接"""
        self._status = ConnectionStatus.CONNECTING
        
        try:
            import asyncpg
            
            # 创建连接池
            self._async_pool = await asyncpg.create_pool(
                host=self.config.host,
                port=self.config.port,
                database=self.config.database,
                user=self.config.username,
                password=self.config.password,
                min_size=1,
                max_size=self.config.pool_size,
                timeout=self.config.pool_timeout
            )
            
            self._status = ConnectionStatus.CONNECTED
            self._connected_at = time.time()
            logger.info(f"Connected to PostgreSQL: {self.config.host}:{self.config.port}/{self.config.database}")
            return True
            
        except Exception as e:
            self._status = ConnectionStatus.ERROR
            self._last_error = str(e)
            logger.error(f"Failed to connect to PostgreSQL: {e}")
            return False
    
    async def disconnect(self) -> None:
        """断开连接"""
        if self._async_pool:
            await self._async_pool.close()
            self._async_pool = None
        
        self._status = ConnectionStatus.DISCONNECTED
        self._connected_at = None
        logger.info(f"Disconnected from PostgreSQL: {self.name}")
    
    async def test_connection(self) -> tuple[bool, Optional[str]]:
        """测试连接"""
        try:
            if not self._async_pool:
                return False, "Not connected"
            
            async with self._async_pool.acquire() as conn:
                await conn.execute("SELECT 1")
            
            return True, None
            
        except Exception as e:
            return False, str(e)
    
    async def execute_query(
        self,
        query: str,
        params: Optional[dict[str, Any]] = None
    ) -> QueryResult:
        """执行查询"""
        if not self._async_pool:
            return QueryResult(success=False, error="Not connected")
        
        start_time = time.time()
        
        try:
            async with self._async_pool.acquire() as conn:
                # 执行查询
                if params:
                    rows = await conn.fetch(query, *params.values())
                else:
                    rows = await conn.fetch(query)
                
                # 获取列名
                if rows:
                    columns = list(rows[0].keys())
                    data = [dict(row) for row in rows]
                else:
                    columns = []
                    data = []
                
                execution_time = (time.time() - start_time) * 1000
                
                return QueryResult(
                    success=True,
                    columns=columns,
                    rows=data,
                    row_count=len(data),
                    execution_time_ms=execution_time
                )
                
        except Exception as e:
            logger.error(f"Query execution failed: {e}")
            return QueryResult(
                success=False,
                error=str(e),
                execution_time_ms=(time.time() - start_time) * 1000
            )
    
    async def execute_update(
        self,
        query: str,
        params: Optional[dict[str, Any]] = None
    ) -> QueryResult:
        """执行更新"""
        if not self._async_pool:
            return QueryResult(success=False, error="Not connected")
        
        start_time = time.time()
        
        try:
            async with self._async_pool.acquire() as conn:
                result = await conn.execute(query, *(params.values() if params else ()))
                
                # 解析影响行数
                # PostgreSQL返回格式: "UPDATE 5"
                parts = result.split()
                affected_rows = int(parts[1]) if len(parts) > 1 else 0
                
                execution_time = (time.time() - start_time) * 1000
                
                return QueryResult(
                    success=True,
                    affected_rows=affected_rows,
                    execution_time_ms=execution_time
                )
                
        except Exception as e:
            logger.error(f"Update execution failed: {e}")
            return QueryResult(
                success=False,
                error=str(e),
                execution_time_ms=(time.time() - start_time) * 1000
            )
    
    async def get_tables(
        self,
        schema: Optional[str] = None,
        include_views: bool = True
    ) -> list[TableInfo]:
        """获取表列表"""
        schema = schema or "public"
        
        query = """
            SELECT 
                table_name,
                table_type,
                obj_description((table_schema || '.' || table_name)::regclass) as table_comment
            FROM information_schema.tables
            WHERE table_schema = $1
        """
        
        if not include_views:
            query += " AND table_type = 'BASE TABLE'"
        
        query += " ORDER BY table_name"
        
        result = await self.execute_query(query, {"schema": schema})
        
        if not result.success:
            return []
        
        tables = []
        for row in result.rows:
            table_type = "view" if row["table_type"] == "VIEW" else "table"
            tables.append(TableInfo(
                name=row["table_name"],
                schema=schema,
                type=table_type,
                comment=row.get("table_comment")
            ))
        
        return tables
    
    async def get_table_schema(
        self,
        table_name: str,
        schema: Optional[str] = None
    ) -> TableInfo:
        """获取表结构"""
        schema = schema or "public"
        
        # 获取表信息
        table_query = """
            SELECT 
                obj_description((table_schema || '.' || table_name)::regclass) as table_comment
            FROM information_schema.tables
            WHERE table_schema = $1 AND table_name = $2
        """
        
        table_result = await self.execute_query(table_query, {"schema": schema, "table": table_name})
        table_comment = table_result.rows[0].get("table_comment") if table_result.success and table_result.rows else None
        
        # 获取列信息
        columns_query = """
            SELECT 
                column_name,
                data_type,
                is_nullable,
                column_default,
                col_description((table_schema || '.' || table_name)::regclass, ordinal_position) as column_comment,
                character_maximum_length,
                numeric_precision,
                numeric_scale
            FROM information_schema.columns
            WHERE table_schema = $1 AND table_name = $2
            ORDER BY ordinal_position
        """
        
        columns_result = await self.execute_query(columns_query, {"schema": schema, "table": table_name})
        
        columns = []
        if columns_result.success:
            for row in columns_result.rows:
                # 构建完整的数据类型
                data_type = row["data_type"]
                if row.get("character_maximum_length"):
                    data_type += f"({row['character_maximum_length']})"
                elif row.get("numeric_precision"):
                    if row.get("numeric_scale"):
                        data_type += f"({row['numeric_precision']},{row['numeric_scale']})"
                    else:
                        data_type += f"({row['numeric_precision']})"
                
                columns.append(ColumnInfo(
                    name=row["column_name"],
                    type=data_type,
                    nullable=row["is_nullable"] == "YES",
                    default=row.get("column_default"),
                    comment=row.get("column_comment")
                ))
        
        # 获取主键信息
        pk_query = """
            SELECT kcu.column_name
            FROM information_schema.table_constraints tc
            JOIN information_schema.key_column_usage kcu
                ON tc.constraint_name = kcu.constraint_name
                AND tc.table_schema = kcu.table_schema
            WHERE tc.constraint_type = 'PRIMARY KEY'
                AND tc.table_schema = $1
                AND tc.table_name = $2
        """
        
        pk_result = await self.execute_query(pk_query, {"schema": schema, "table": table_name})
        primary_keys = [row["column_name"] for row in pk_result.rows] if pk_result.success else []
        
        # 标记主键
        for col in columns:
            col.primary_key = col.name in primary_keys
        
        return TableInfo(
            name=table_name,
            schema=schema,
            type="table",
            comment=table_comment,
            columns=columns
        )
    
    async def get_table_preview(
        self,
        table_name: str,
        schema: Optional[str] = None,
        limit: int = 100
    ) -> QueryResult:
        """获取表数据预览"""
        schema = schema or "public"
        query = f'SELECT * FROM "{schema}"."{table_name}" LIMIT {limit}'
        return await self.execute_query(query)
    
    async def get_row_count(
        self,
        table_name: str,
        schema: Optional[str] = None
    ) -> int:
        """获取表行数"""
        schema = schema or "public"
        query = f'SELECT COUNT(*) as count FROM "{schema}"."{table_name}"'
        result = await self.execute_query(query)
        if result.success and result.rows:
            return result.rows[0]["count"]
        return 0
    
    async def execute_query_stream(
        self,
        query: str,
        params: Optional[dict[str, Any]] = None,
        batch_size: int = 1000
    ) -> AsyncIterator[list[dict[str, Any]]]:
        """流式查询"""
        if not self._async_pool:
            raise RuntimeError("Not connected")
        
        async with self._async_pool.acquire() as conn:
            # 使用游标进行流式查询
            async with conn.transaction():
                cursor = conn.cursor(query, *(params.values() if params else ()))
                
                batch = []
                async for row in cursor:
                    batch.append(dict(row))
                    if len(batch) >= batch_size:
                        yield batch
                        batch = []
                
                if batch:
                    yield batch