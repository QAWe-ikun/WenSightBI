"""
指标引擎 - 管理指标定义和计算
"""

from typing import Any, Optional
from enum import Enum
from datetime import datetime
from dataclasses import dataclass, field
import re


class MetricType(str, Enum):
    """指标类型"""
    ATOMIC = "atomic"        # 原子指标
    DERIVED = "derived"      # 派生指标
    COMPOSITE = "composite"  # 复合指标


class AggregationType(str, Enum):
    """聚合类型"""
    SUM = "SUM"
    COUNT = "COUNT"
    AVG = "AVG"
    MAX = "MAX"
    MIN = "MIN"
    COUNT_DISTINCT = "COUNT_DISTINCT"


class TimeGranularity(str, Enum):
    """时间粒度"""
    DAY = "day"
    WEEK = "week"
    MONTH = "month"
    QUARTER = "quarter"
    YEAR = "year"


@dataclass
class MetricDefinition:
    """指标定义"""
    name: str
    display_name: str
    description: str
    metric_type: MetricType
    aggregation: AggregationType
    source_table: str
    source_column: str
    
    # 维度
    dimensions: list[str] = field(default_factory=list)
    
    # 筛选条件
    filters: list[dict[str, Any]] = field(default_factory=list)
    
    # 时间配置
    time_column: str = "created_at"
    time_granularity: TimeGranularity = TimeGranularity.DAY
    
    # 派生指标配置
    base_metrics: list[str] = field(default_factory=list)
    formula: Optional[str] = None
    
    # 元数据
    unit: str = ""
    format: str = "#,##0"
    owner: str = ""
    tags: list[str] = field(default_factory=list)
    
    def generate_sql(self, where_clause: str = "") -> str:
        """生成SQL"""
        if self.metric_type == MetricType.ATOMIC:
            return self._generate_atomic_sql(where_clause)
        elif self.metric_type == MetricType.DERIVED:
            return self._generate_derived_sql(where_clause)
        else:
            return self._generate_composite_sql(where_clause)
    
    def _generate_atomic_sql(self, where_clause: str) -> str:
        """生成原子指标SQL"""
        agg_func = self.aggregation.value
        
        if self.aggregation == AggregationType.COUNT_DISTINCT:
            agg_expr = f"COUNT(DISTINCT {self.source_column})"
        else:
            agg_expr = f"{agg_func}({self.source_column})"
        
        sql = f"""
SELECT
    {self.time_column},
    {agg_expr} as {self.name}
FROM {self.source_table}
"""
        
        if where_clause:
            sql += f"WHERE {where_clause}\n"
        
        sql += f"GROUP BY {self.time_column}\n"
        sql += f"ORDER BY {self.time_column}"
        
        return sql.strip()
    
    def _generate_derived_sql(self, where_clause: str) -> str:
        """生成派生指标SQL"""
        # 简单的派生指标，如环比、同比
        if "环比" in self.display_name or "mom" in self.name.lower():
            return f"""
WITH current_period AS (
    SELECT
        {self.time_column},
        {self.aggregation.value}({self.source_column}) as current_value
    FROM {self.source_table}
    WHERE {where_clause if where_clause else '1=1'}
    GROUP BY {self.time_column}
),
previous_period AS (
    SELECT
        {self.time_column} + INTERVAL '1 {self.time_granularity.value}' as {self.time_column},
        {self.aggregation.value}({self.source_column}) as previous_value
    FROM {self.source_table}
    WHERE {where_clause if where_clause else '1=1'}
    GROUP BY {self.time_column}
)
SELECT
    c.{self.time_column},
    c.current_value,
    p.previous_value,
    (c.current_value - p.previous_value) / NULLIF(p.previous_value, 0) * 100 as {self.name}
FROM current_period c
LEFT JOIN previous_period p ON c.{self.time_column} = p.{self.time_column}
ORDER BY c.{self.time_column}
"""
        return ""
    
    def _generate_composite_sql(self, where_clause: str) -> str:
        """生成复合指标SQL"""
        if not self.formula:
            return ""
        
        # 解析公式，替换指标名称
        formula = self.formula
        for metric_name in self.base_metrics:
            formula = formula.replace(
                metric_name,
                f"(SELECT {self.aggregation.value}({self.source_column}) FROM {self.source_table})"
            )
        
        return f"SELECT {formula} as {self.name}"


@dataclass
class MetricValue:
    """指标值"""
    metric_name: str
    value: float
    dimensions: dict[str, Any] = field(default_factory=dict)
    time: datetime
    granularity: TimeGranularity
    
    # 对比值
    previous_value: Optional[float] = None
    change_rate: Optional[float] = None


class MetricEngine:
    """
    指标引擎
    
    功能：
    - 管理指标定义
    - 计算指标值
    - 生成指标SQL
    - 指标血缘追踪
    """
    
    def __init__(self):
        self._metrics: dict[str, MetricDefinition] = {}
    
    def register_metric(self, metric: MetricDefinition) -> str:
        """注册指标"""
        self._metrics[metric.name] = metric
        return metric.name
    
    def get_metric(self, name: str) -> Optional[MetricDefinition]:
        """获取指标定义"""
        return self._metrics.get(name)
    
    def list_metrics(self) -> list[MetricDefinition]:
        """列出所有指标"""
        return list(self._metrics.values())
    
    def list_metrics_by_type(self, metric_type: MetricType) -> list[MetricDefinition]:
        """按类型列出指标"""
        return [m for m in self._metrics.values() if m.metric_type == metric_type]
    
    def list_metrics_by_dimension(self, dimension: str) -> list[MetricDefinition]:
        """按维度列出指标"""
        return [m for m in self._metrics.values() if dimension in m.dimensions]
    
    def generate_metric_sql(
        self,
        metric_name: str,
        dimensions: Optional[list[str]] = None,
        filters: Optional[dict[str, Any]] = None,
        time_range: Optional[tuple[datetime, datetime]] = None
    ) -> str:
        """生成指标查询SQL"""
        metric = self._metrics.get(metric_name)
        if not metric:
            raise ValueError(f"指标 {metric_name} 不存在")
        
        # 构建WHERE条件
        where_conditions = []
        
        if time_range:
            start_time, end_time = time_range
            where_conditions.append(
                f"{metric.time_column} BETWEEN '{start_time}' AND '{end_time}'"
            )
        
        if filters:
            for key, value in filters.items():
                if isinstance(value, list):
                    where_conditions.append(f"{key} IN ({', '.join(repr(v) for v in value)})")
                else:
                    where_conditions.append(f"{key} = {repr(value)}")
        
        where_clause = " AND ".join(where_conditions)
        
        # 生成SQL
        base_sql = metric.generate_sql(where_clause)
        
        # 添加维度
        if dimensions:
            # 修改GROUP BY
            dim_columns = ", ".join(dimensions)
            base_sql = base_sql.replace(
                f"GROUP BY {metric.time_column}",
                f"GROUP BY {metric.time_column}, {dim_columns}"
            )
        
        return base_sql
    
    def calculate_metric(
        self,
        metric_name: str,
        connector: Any,
        dimensions: Optional[list[str]] = None,
        filters: Optional[dict[str, Any]] = None,
        time_range: Optional[tuple[datetime, datetime]] = None
    ) -> list[MetricValue]:
        """计算指标值"""
        sql = self.generate_metric_sql(metric_name, dimensions, filters, time_range)
        
        # 执行查询
        # result = connector.execute_query(sql)
        
        # 转换为MetricValue
        # values = []
        # for row in result.rows:
        #     values.append(MetricValue(
        #         metric_name=metric_name,
        #         value=row.get(metric_name),
        #         dimensions={dim: row.get(dim) for dim in (dimensions or [])},
        #         time=row.get("time_column"),
        #         granularity=metric.time_granularity
        #     ))
        
        # return values
        return []
    
    def get_metric_lineage(self, metric_name: str) -> dict[str, Any]:
        """获取指标血缘"""
        metric = self._metrics.get(metric_name)
        if not metric:
            return {}
        
        lineage = {
            "metric": metric_name,
            "type": metric.metric_type.value,
            "sources": [],
            "dependencies": []
        }
        
        if metric.metric_type == MetricType.ATOMIC:
            lineage["sources"].append({
                "table": metric.source_table,
                "column": metric.source_column
            })
        
        elif metric.metric_type in [MetricType.DERIVED, MetricType.COMPOSITE]:
            for base_metric_name in metric.base_metrics:
                base_metric = self._metrics.get(base_metric_name)
                if base_metric:
                    lineage["dependencies"].append(base_metric_name)
                    lineage["sources"].extend(
                        self.get_metric_lineage(base_metric_name).get("sources", [])
                    )
        
        return lineage
    
    def validate_metric(self, metric_name: str) -> list[dict[str, Any]]:
        """验证指标定义"""
        metric = self._metrics.get(metric_name)
        if not metric:
            return [{"type": "not_found", "message": f"指标 {metric_name} 不存在"}]
        
        errors = []
        
        # 检查派生指标的依赖
        if metric.metric_type in [MetricType.DERIVED, MetricType.COMPOSITE]:
            for base_name in metric.base_metrics:
                if base_name not in self._metrics:
                    errors.append({
                        "type": "missing_dependency",
                        "message": f"依赖的指标 {base_name} 不存在"
                    })
        
        # 检查公式
        if metric.formula:
            # 检查公式中的指标引用
            referenced_metrics = re.findall(r'\b([a-z_][a-z0-9_]*)\b', metric.formula)
            for ref in referenced_metrics:
                if ref not in self.base_metrics and ref not in self._metrics:
                    errors.append({
                        "type": "invalid_formula",
                        "message": f"公式中引用了未定义的指标 {ref}"
                    })
        
        return errors
    
    def get_metric_summary(self) -> dict[str, Any]:
        """获取指标摘要"""
        return {
            "total_count": len(self._metrics),
            "by_type": {
                metric_type.value: len(self.list_metrics_by_type(metric_type))
                for metric_type in MetricType
            },
            "metrics": [
                {
                    "name": m.name,
                    "display_name": m.display_name,
                    "type": m.metric_type.value,
                    "aggregation": m.aggregation.value,
                    "source": f"{m.source_table}.{m.source_column}",
                    "dimensions": m.dimensions,
                    "unit": m.unit
                }
                for m in self._metrics.values()
            ]
        }