"""
元数据管理器 - 管理数据仓库元数据
"""

from typing import Any, Optional
from datetime import datetime
import json

from wensight_bi_core.warehouse.models import (
    TableMetadata,
    ColumnMetadata,
    MetricDefinition,
    ETLJob,
    DataLineage,
    TableType,
    ColumnType
)


class MetadataManager:
    """
    元数据管理器
    
    功能：
    - 管理表元数据
    - 管理指标定义
    - 管理ETL作业
    - 管理数据血缘
    """
    
    def __init__(self, db_connection: Optional[Any] = None):
        self._db = db_connection
        self._tables: dict[str, TableMetadata] = {}
        self._metrics: dict[str, MetricDefinition] = {}
        self._etl_jobs: dict[str, ETLJob] = {}
        self._lineages: list[DataLineage] = []
    
    # ==================== 表元数据管理 ====================
    
    async def register_table(self, table: TableMetadata) -> bool:
        """注册表元数据"""
        key = f"{table.schema_name}.{table.name}"
        table.updated_at = datetime.now()
        self._tables[key] = table
        
        # 持久化到数据库
        if self._db:
            await self._save_table_to_db(table)
        
        return True
    
    async def get_table(self, schema_name: str, table_name: str) -> Optional[TableMetadata]:
        """获取表元数据"""
        key = f"{schema_name}.{table_name}"
        return self._tables.get(key)
    
    async def list_tables(
        self,
        table_type: Optional[TableType] = None,
        schema_name: Optional[str] = None,
        tags: Optional[list[str]] = None
    ) -> list[TableMetadata]:
        """列出表元数据"""
        tables = list(self._tables.values())
        
        if table_type:
            tables = [t for t in tables if t.table_type == table_type]
        
        if schema_name:
            tables = [t for t in tables if t.schema_name == schema_name]
        
        if tags:
            tables = [t for t in tables if any(tag in t.tags for tag in tags)]
        
        return tables
    
    async def update_table(self, table: TableMetadata) -> bool:
        """更新表元数据"""
        key = f"{table.schema_name}.{table.name}"
        if key not in self._tables:
            return False
        
        table.updated_at = datetime.now()
        self._tables[key] = table
        
        if self._db:
            await self._save_table_to_db(table)
        
        return True
    
    async def delete_table(self, schema_name: str, table_name: str) -> bool:
        """删除表元数据"""
        key = f"{schema_name}.{table_name}"
        if key in self._tables:
            del self._tables[key]
            return True
        return False
    
    # ==================== 指标管理 ====================
    
    async def register_metric(self, metric: MetricDefinition) -> bool:
        """注册指标定义"""
        metric.updated_at = datetime.now()
        self._metrics[metric.id] = metric
        
        if self._db:
            await self._save_metric_to_db(metric)
        
        return True
    
    async def get_metric(self, metric_id: str) -> Optional[MetricDefinition]:
        """获取指标定义"""
        return self._metrics.get(metric_id)
    
    async def list_metrics(
        self,
        metric_type: Optional[str] = None,
        owner: Optional[str] = None
    ) -> list[MetricDefinition]:
        """列出指标定义"""
        metrics = list(self._metrics.values())
        
        if metric_type:
            metrics = [m for m in metrics if m.metric_type == metric_type]
        
        if owner:
            metrics = [m for m in metrics if m.owner == owner]
        
        return metrics
    
    async def get_metric_sql(
        self,
        metric_id: str,
        dimensions: Optional[list[str]] = None,
        filters: Optional[dict[str, Any]] = None,
        time_grain: str = "day"
    ) -> str:
        """生成指标查询SQL"""
        metric = self._metrics.get(metric_id)
        if not metric:
            raise ValueError(f"指标不存在: {metric_id}")
        
        # 构建SELECT
        select_parts = []
        
        # 添加维度
        if dimensions:
            for dim in dimensions:
                select_parts.append(dim)
        
        # 添加度量
        select_parts.append(f"{metric.calculation} as {metric.id}")
        
        # 构建FROM
        from_clause = f"FROM {metric.data_source}"
        
        # 构建WHERE
        where_parts = []
        
        # 添加默认过滤条件
        for f in metric.filters:
            where_parts.append(f["condition"])
        
        # 添加自定义过滤条件
        if filters:
            for key, value in filters.items():
                if isinstance(value, list):
                    where_parts.append(f"{key} IN ({', '.join(map(str, value))})")
                else:
                    where_parts.append(f"{key} = '{value}'")
        
        where_clause = " AND ".join(where_parts) if where_parts else "1=1"
        
        # 构建GROUP BY
        group_by = ""
        if dimensions:
            group_by = f"GROUP BY {', '.join(dimensions)}"
        
        # 组装SQL
        sql = f"""
SELECT {', '.join(select_parts)}
{from_clause}
WHERE {where_clause}
{group_by}
""".strip()
        
        return sql
    
    # ==================== ETL作业管理 ====================
    
    async def register_etl_job(self, job: ETLJob) -> bool:
        """注册ETL作业"""
        job.updated_at = datetime.now()
        self._etl_jobs[job.id] = job
        
        if self._db:
            await self._save_etl_job_to_db(job)
        
        return True
    
    async def get_etl_job(self, job_id: str) -> Optional[ETLJob]:
        """获取ETL作业"""
        return self._etl_jobs.get(job_id)
    
    async def list_etl_jobs(
        self,
        enabled: Optional[bool] = None
    ) -> list[ETLJob]:
        """列出ETL作业"""
        jobs = list(self._etl_jobs.values())
        
        if enabled is not None:
            jobs = [j for j in jobs if j.enabled == enabled]
        
        return jobs
    
    # ==================== 数据血缘管理 ====================
    
    async def add_lineage(self, lineage: DataLineage) -> bool:
        """添加数据血缘"""
        self._lineages.append(lineage)
        
        if self._db:
            await self._save_lineage_to_db(lineage)
        
        return True
    
    async def get_upstream_lineage(
        self,
        table_name: str,
        column_name: Optional[str] = None
    ) -> list[DataLineage]:
        """获取上游血缘"""
        lineages = [l for l in self._lineages if l.target_table == table_name]
        
        if column_name:
            lineages = [l for l in lineages if l.target_column == column_name]
        
        return lineages
    
    async def get_downstream_lineage(
        self,
        table_name: str,
        column_name: Optional[str] = None
    ) -> list[DataLineage]:
        """获取下游血缘"""
        lineages = [l for l in self._lineages if l.source_table == table_name]
        
        if column_name:
            lineages = [l for l in lineages if l.source_column == column_name]
        
        return lineages
    
    # ==================== 数据库持久化 ====================
    
    async def _save_table_to_db(self, table: TableMetadata):
        """保存表元数据到数据库"""
        # TODO: 实现数据库持久化
        pass
    
    async def _save_metric_to_db(self, metric: MetricDefinition):
        """保存指标定义到数据库"""
        # TODO: 实现数据库持久化
        pass
    
    async def _save_etl_job_to_db(self, job: ETLJob):
        """保存ETL作业到数据库"""
        # TODO: 实现数据库持久化
        pass
    
    async def _save_lineage_to_db(self, lineage: DataLineage):
        """保存数据血缘到数据库"""
        # TODO: 实现数据库持久化
        pass
    
    # ==================== 导入导出 ====================
    
    def export_metadata(self) -> dict[str, Any]:
        """导出元数据"""
        return {
            "tables": {k: v.model_dump() for k, v in self._tables.items()},
            "metrics": {k: v.model_dump() for k, v in self._metrics.items()},
            "etl_jobs": {k: v.model_dump() for k, v in self._etl_jobs.items()},
            "lineages": [l.model_dump() for l in self._lineages]
        }
    
    def import_metadata(self, data: dict[str, Any]):
        """导入元数据"""
        if "tables" in data:
            for k, v in data["tables"].items():
                self._tables[k] = TableMetadata(**v)
        
        if "metrics" in data:
            for k, v in data["metrics"].items():
                self._metrics[k] = MetricDefinition(**v)
        
        if "etl_jobs" in data:
            for k, v in data["etl_jobs"].items():
                self._etl_jobs[k] = ETLJob(**v)
        
        if "lineages" in data:
            for v in data["lineages"]:
                self._lineages.append(DataLineage(**v))