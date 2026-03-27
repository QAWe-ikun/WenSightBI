"""
建模引擎 - 管理维度表和事实表
"""

from typing import Any, Optional
from enum import Enum
from datetime import datetime
from dataclasses import dataclass, field
import json


class TableType(str, Enum):
    """表类型"""
    DIMENSION = "dimension"  # 维度表
    FACT = "fact"           # 事实表
    AGGREGATE = "aggregate"  # 汇总表


class GrainType(str, Enum):
    """粒度类型"""
    TRANSACTION = "transaction"  # 事务粒度
    PERIODIC = "periodic"        # 周期快照
    ACCUMULATING = "accumulating"  # 累积快照


@dataclass
class Column:
    """列定义"""
    name: str
    data_type: str
    description: str = ""
    is_primary_key: bool = False
    is_foreign_key: bool = False
    foreign_key_table: Optional[str] = None
    foreign_key_column: Optional[str] = None
    is_nullable: bool = True
    default_value: Optional[Any] = None
    
    def to_ddl(self) -> str:
        """生成DDL"""
        ddl = f"{self.name} {self.data_type}"
        if self.is_primary_key:
            ddl += " PRIMARY KEY"
        if not self.is_nullable:
            ddl += " NOT NULL"
        if self.default_value is not None:
            ddl += f" DEFAULT {self.default_value}"
        return ddl


@dataclass
class DimensionTable:
    """维度表"""
    name: str
    description: str
    columns: list[Column] = field(default_factory=list)
    surrogate_key: str = "id"
    natural_keys: list[str] = field(default_factory=list)
    is_slowly_changing: bool = False
    scd_type: int = 1  # SCD类型: 1, 2, 3
    
    def to_ddl(self) -> str:
        """生成DDL"""
        columns_ddl = ",\n    ".join(col.to_ddl() for col in self.columns)
        
        # 添加SCD2字段
        if self.scd_type == 2:
            columns_ddl += ",\n    effective_date TIMESTAMP"
            columns_ddl += ",\n    expiry_date TIMESTAMP"
            columns_ddl += ",\n    is_current BOOLEAN DEFAULT TRUE"
        
        return f"""CREATE TABLE {self.name} (
    {columns_ddl}
);

COMMENT ON TABLE {self.name} IS '{self.description}';
"""


@dataclass
class FactTable:
    """事实表"""
    name: str
    description: str
    grain: GrainType = GrainType.TRANSACTION
    columns: list[Column] = field(default_factory=list)
    measures: list[str] = field(default_factory=list)
    dimension_keys: list[str] = field(default_factory=list)
    
    def to_ddl(self) -> str:
        """生成DDL"""
        columns_ddl = ",\n    ".join(col.to_ddl() for col in self.columns)
        
        # 添加外键约束
        fk_constraints = []
        for col in self.columns:
            if col.is_foreign_key and col.foreign_key_table:
                fk_constraints.append(
                    f"    FOREIGN KEY ({col.name}) REFERENCES {col.foreign_key_table}({col.foreign_key_column})"
                )
        
        all_ddl = [columns_ddl] + fk_constraints
        full_ddl = ",\n".join(all_ddl)
        
        return f"""CREATE TABLE {self.name} (
{full_ddl}
);

COMMENT ON TABLE {self.name} IS '{self.description}';
"""


class ModelingEngine:
    """
    建模引擎
    
    功能：
    - 管理维度表定义
    - 管理事实表定义
    - 生成DDL语句
    - 验证模型一致性
    """
    
    def __init__(self):
        self._dimensions: dict[str, DimensionTable] = {}
        self._facts: dict[str, FactTable] = {}
    
    def create_dimension(self, dimension: DimensionTable) -> str:
        """创建维度表"""
        self._dimensions[dimension.name] = dimension
        return dimension.name
    
    def create_fact(self, fact: FactTable) -> str:
        """创建事实表"""
        self._facts[fact.name] = fact
        return fact.name
    
    def get_dimension(self, name: str) -> Optional[DimensionTable]:
        """获取维度表"""
        return self._dimensions.get(name)
    
    def get_fact(self, name: str) -> Optional[FactTable]:
        """获取事实表"""
        return self._facts.get(name)
    
    def list_dimensions(self) -> list[DimensionTable]:
        """列出所有维度表"""
        return list(self._dimensions.values())
    
    def list_facts(self) -> list[FactTable]:
        """列出所有事实表"""
        return list(self._facts.values())
    
    def generate_schema_ddl(self) -> dict[str, str]:
        """生成所有表的DDL"""
        ddl = {}
        
        # 先生成维度表
        for dim in self._dimensions.values():
            ddl[dim.name] = dim.to_ddl()
        
        # 再生成事实表
        for fact in self._facts.values():
            ddl[fact.name] = fact.to_ddl()
        
        return ddl
    
    def validate_model(self) -> list[dict[str, Any]]:
        """验证模型一致性"""
        errors = []
        
        # 检查事实表的外键是否有效
        for fact in self._facts.values():
            for col in fact.columns:
                if col.is_foreign_key:
                    if col.foreign_key_table not in self._dimensions:
                        errors.append({
                            "type": "missing_dimension",
                            "table": fact.name,
                            "column": col.name,
                            "message": f"引用的维度表 {col.foreign_key_table} 不存在"
                        })
        
        # 检查维度表的主键
        for dim in self._dimensions.values():
            has_pk = any(col.is_primary_key for col in dim.columns)
            if not has_pk:
                errors.append({
                    "type": "missing_primary_key",
                    "table": dim.name,
                    "message": "维度表缺少主键"
                })
        
        return errors
    
    def get_model_summary(self) -> dict[str, Any]:
        """获取模型摘要"""
        return {
            "dimension_count": len(self._dimensions),
            "fact_count": len(self._facts),
            "dimensions": [
                {
                    "name": dim.name,
                    "description": dim.description,
                    "column_count": len(dim.columns),
                    "scd_type": dim.scd_type if dim.is_slowly_changing else None
                }
                for dim in self._dimensions.values()
            ],
            "facts": [
                {
                    "name": fact.name,
                    "description": fact.description,
                    "grain": fact.grain.value,
                    "measure_count": len(fact.measures),
                    "dimension_count": len(fact.dimension_keys)
                }
                for fact in self._facts.values()
            ]
        }
    
    def export_model(self) -> str:
        """导出模型为JSON"""
        model = {
            "dimensions": [],
            "facts": []
        }
        
        for dim in self._dimensions.values():
            model["dimensions"].append({
                "name": dim.name,
                "description": dim.description,
                "columns": [
                    {
                        "name": col.name,
                        "data_type": col.data_type,
                        "description": col.description,
                        "is_primary_key": col.is_primary_key,
                        "is_foreign_key": col.is_foreign_key,
                        "foreign_key_table": col.foreign_key_table,
                        "foreign_key_column": col.foreign_key_column
                    }
                    for col in dim.columns
                ],
                "surrogate_key": dim.surrogate_key,
                "natural_keys": dim.natural_keys,
                "is_slowly_changing": dim.is_slowly_changing,
                "scd_type": dim.scd_type
            })
        
        for fact in self._facts.values():
            model["facts"].append({
                "name": fact.name,
                "description": fact.description,
                "grain": fact.grain.value,
                "columns": [
                    {
                        "name": col.name,
                        "data_type": col.data_type,
                        "description": col.description,
                        "is_primary_key": col.is_primary_key,
                        "is_foreign_key": col.is_foreign_key,
                        "foreign_key_table": col.foreign_key_table,
                        "foreign_key_column": col.foreign_key_column
                    }
                    for col in fact.columns
                ],
                "measures": fact.measures,
                "dimension_keys": fact.dimension_keys
            })
        
        return json.dumps(model, indent=2, ensure_ascii=False)
    
    def import_model(self, model_json: str) -> None:
        """从JSON导入模型"""
        model = json.loads(model_json)
        
        for dim_data in model.get("dimensions", []):
            columns = [
                Column(
                    name=col["name"],
                    data_type=col["data_type"],
                    description=col.get("description", ""),
                    is_primary_key=col.get("is_primary_key", False),
                    is_foreign_key=col.get("is_foreign_key", False),
                    foreign_key_table=col.get("foreign_key_table"),
                    foreign_key_column=col.get("foreign_key_column")
                )
                for col in dim_data.get("columns", [])
            ]
            
            dim = DimensionTable(
                name=dim_data["name"],
                description=dim_data.get("description", ""),
                columns=columns,
                surrogate_key=dim_data.get("surrogate_key", "id"),
                natural_keys=dim_data.get("natural_keys", []),
                is_slowly_changing=dim_data.get("is_slowly_changing", False),
                scd_type=dim_data.get("scd_type", 1)
            )
            
            self._dimensions[dim.name] = dim
        
        for fact_data in model.get("facts", []):
            columns = [
                Column(
                    name=col["name"],
                    data_type=col["data_type"],
                    description=col.get("description", ""),
                    is_primary_key=col.get("is_primary_key", False),
                    is_foreign_key=col.get("is_foreign_key", False),
                    foreign_key_table=col.get("foreign_key_table"),
                    foreign_key_column=col.get("foreign_key_column")
                )
                for col in fact_data.get("columns", [])
            ]
            
            fact = FactTable(
                name=fact_data["name"],
                description=fact_data.get("description", ""),
                grain=GrainType(fact_data.get("grain", "transaction")),
                columns=columns,
                measures=fact_data.get("measures", []),
                dimension_keys=fact_data.get("dimension_keys", [])
            )
            
            self._facts[fact.name] = fact