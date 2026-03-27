"""
建模API - 数据建模管理接口
"""

from typing import Any, Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from datetime import datetime

router = APIRouter(prefix="/modeling", tags=["Modeling"])


class ColumnDefinition(BaseModel):
    """列定义"""
    name: str
    data_type: str
    description: str = ""
    is_primary_key: bool = False
    is_foreign_key: bool = False
    foreign_key_table: Optional[str] = None
    foreign_key_column: Optional[str] = None


class DimensionTableCreate(BaseModel):
    """创建维度表请求"""
    name: str
    description: str
    columns: list[ColumnDefinition]
    surrogate_key: str = "id"
    natural_keys: list[str] = []
    is_slowly_changing: bool = False
    scd_type: int = 1


class FactTableCreate(BaseModel):
    """创建事实表请求"""
    name: str
    description: str
    grain: str = "transaction"
    columns: list[ColumnDefinition]
    measures: list[str] = []
    dimension_keys: list[str] = []


# 模拟存储
_dimensions: dict[str, dict[str, Any]] = {}
_facts: dict[str, dict[str, Any]] = {}


@router.post("/dimensions")
async def create_dimension(dimension: DimensionTableCreate):
    """创建维度表"""
    if dimension.name in _dimensions:
        raise HTTPException(status_code=400, detail="维度表已存在")
    
    _dimensions[dimension.name] = {
        "name": dimension.name,
        "description": dimension.description,
        "columns": [col.model_dump() for col in dimension.columns],
        "surrogate_key": dimension.surrogate_key,
        "natural_keys": dimension.natural_keys,
        "is_slowly_changing": dimension.is_slowly_changing,
        "scd_type": dimension.scd_type,
        "created_at": datetime.now()
    }
    
    return {"message": "维度表创建成功", "name": dimension.name}


@router.get("/dimensions")
async def list_dimensions():
    """列出所有维度表"""
    return list(_dimensions.values())


@router.get("/dimensions/{name}")
async def get_dimension(name: str):
    """获取维度表详情"""
    if name not in _dimensions:
        raise HTTPException(status_code=404, detail="维度表不存在")
    
    return _dimensions[name]


@router.delete("/dimensions/{name}")
async def delete_dimension(name: str):
    """删除维度表"""
    if name not in _dimensions:
        raise HTTPException(status_code=404, detail="维度表不存在")
    
    del _dimensions[name]
    return {"message": "维度表已删除"}


@router.post("/facts")
async def create_fact(fact: FactTableCreate):
    """创建事实表"""
    if fact.name in _facts:
        raise HTTPException(status_code=400, detail="事实表已存在")
    
    _facts[fact.name] = {
        "name": fact.name,
        "description": fact.description,
        "grain": fact.grain,
        "columns": [col.model_dump() for col in fact.columns],
        "measures": fact.measures,
        "dimension_keys": fact.dimension_keys,
        "created_at": datetime.now()
    }
    
    return {"message": "事实表创建成功", "name": fact.name}


@router.get("/facts")
async def list_facts():
    """列出所有事实表"""
    return list(_facts.values())


@router.get("/facts/{name}")
async def get_fact(name: str):
    """获取事实表详情"""
    if name not in _facts:
        raise HTTPException(status_code=404, detail="事实表不存在")
    
    return _facts[name]


@router.delete("/facts/{name}")
async def delete_fact(name: str):
    """删除事实表"""
    if name not in _facts:
        raise HTTPException(status_code=404, detail="事实表不存在")
    
    del _facts[name]
    return {"message": "事实表已删除"}


@router.get("/models")
async def get_models():
    """获取所有模型"""
    return {
        "dimensions": list(_dimensions.values()),
        "facts": list(_facts.values())
    }


@router.get("/ddl")
async def generate_ddl():
    """生成DDL语句"""
    ddl = {}
    
    # 生成维度表DDL
    for name, dim in _dimensions.items():
        columns_ddl = []
        for col in dim["columns"]:
            col_def = f"    {col['name']} {col['data_type']}"
            if col.get("is_primary_key"):
                col_def += " PRIMARY KEY"
            columns_ddl.append(col_def)
        
        ddl[name] = f"""CREATE TABLE {name} (
{',\n'.join(columns_ddl)}
);

COMMENT ON TABLE {name} IS '{dim['description']}';
"""
    
    # 生成事实表DDL
    for name, fact in _facts.items():
        columns_ddl = []
        fk_constraints = []
        
        for col in fact["columns"]:
            col_def = f"    {col['name']} {col['data_type']}"
            if col.get("is_primary_key"):
                col_def += " PRIMARY KEY"
            columns_ddl.append(col_def)
            
            if col.get("is_foreign_key") and col.get("foreign_key_table"):
                fk_constraints.append(
                    f"    FOREIGN KEY ({col['name']}) REFERENCES {col['foreign_key_table']}({col.get('foreign_key_column', 'id')})"
                )
        
        all_ddl = columns_ddl + fk_constraints
        ddl[name] = f"""CREATE TABLE {name} (
{',\n'.join(all_ddl)}
);

COMMENT ON TABLE {name} IS '{fact['description']}';
"""
    
    return ddl


@router.post("/validate")
async def validate_model():
    """验证模型"""
    errors = []
    
    # 检查事实表的外键是否有效
    for fact_name, fact in _facts.items():
        for col in fact["columns"]:
            if col.get("is_foreign_key"):
                fk_table = col.get("foreign_key_table")
                if fk_table and fk_table not in _dimensions:
                    errors.append({
                        "type": "missing_dimension",
                        "table": fact_name,
                        "column": col["name"],
                        "message": f"引用的维度表 {fk_table} 不存在"
                    })
    
    # 检查维度表的主键
    for dim_name, dim in _dimensions.items():
        has_pk = any(col.get("is_primary_key") for col in dim["columns"])
        if not has_pk:
            errors.append({
                "type": "missing_primary_key",
                "table": dim_name,
                "message": "维度表缺少主键"
            })
    
    return {"valid": len(errors) == 0, "errors": errors}


@router.get("/summary")
async def get_model_summary():
    """获取模型摘要"""
    return {
        "dimension_count": len(_dimensions),
        "fact_count": len(_facts),
        "dimensions": [
            {
                "name": dim["name"],
                "description": dim["description"],
                "column_count": len(dim["columns"])
            }
            for dim in _dimensions.values()
        ],
        "facts": [
            {
                "name": fact["name"],
                "description": fact["description"],
                "grain": fact["grain"],
                "measure_count": len(fact["measures"])
            }
            for fact in _facts.values()
        ]
    }