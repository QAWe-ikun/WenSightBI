"""
元数据API - 元数据管理接口
"""

from typing import Any, Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from datetime import datetime

router = APIRouter(prefix="/metadata", tags=["Metadata"])


class DataDictionaryCreate(BaseModel):
    """创建数据字典请求"""
    name: str
    description: str
    data_type: str
    business_name: str = ""
    business_definition: str = ""
    source_table: str = ""
    source_column: str = ""
    owner: str = ""
    tags: list[str] = []
    classification: str = "内部"


class LineageNodeCreate(BaseModel):
    """创建血缘节点请求"""
    id: str
    name: str
    type: str  # table, column, metric


class LineageEdgeCreate(BaseModel):
    """创建血缘边请求"""
    source: str
    target: str
    transformation: str = ""


# 模拟存储
_dictionaries: dict[str, dict[str, Any]] = {}
_lineage_nodes: dict[str, dict[str, Any]] = {}
_lineage_edges: list[dict[str, Any]] = []


@router.post("/dictionaries")
async def create_dictionary(dictionary: DataDictionaryCreate):
    """创建数据字典"""
    key = f"{dictionary.source_table}.{dictionary.name}"
    
    _dictionaries[key] = {
        "name": dictionary.name,
        "description": dictionary.description,
        "data_type": dictionary.data_type,
        "business_name": dictionary.business_name,
        "business_definition": dictionary.business_definition,
        "source_table": dictionary.source_table,
        "source_column": dictionary.source_column,
        "owner": dictionary.owner,
        "tags": dictionary.tags,
        "classification": dictionary.classification,
        "created_at": datetime.now()
    }
    
    return {"message": "数据字典创建成功", "key": key}


@router.get("/dictionaries")
async def list_dictionaries(table: Optional[str] = None):
    """列出数据字典"""
    dictionaries = list(_dictionaries.values())
    
    if table:
        dictionaries = [d for d in dictionaries if d["source_table"] == table]
    
    return dictionaries


@router.get("/dictionaries/{table}/{column}")
async def get_dictionary(table: str, column: str):
    """获取数据字典详情"""
    key = f"{table}.{column}"
    
    if key not in _dictionaries:
        raise HTTPException(status_code=404, detail="数据字典不存在")
    
    return _dictionaries[key]


@router.put("/dictionaries/{table}/{column}")
async def update_dictionary(table: str, column: str, updates: dict[str, Any]):
    """更新数据字典"""
    key = f"{table}.{column}"
    
    if key not in _dictionaries:
        raise HTTPException(status_code=404, detail="数据字典不存在")
    
    _dictionaries[key].update(updates)
    _dictionaries[key]["updated_at"] = datetime.now()
    
    return {"message": "数据字典更新成功"}


@router.get("/search")
async def search_dictionaries(keyword: str):
    """搜索数据字典"""
    keyword_lower = keyword.lower()
    results = []
    
    for d in _dictionaries.values():
        if (
            keyword_lower in d["name"].lower() or
            keyword_lower in d.get("business_name", "").lower() or
            keyword_lower in d.get("business_definition", "").lower() or
            keyword_lower in d.get("description", "").lower() or
            any(keyword_lower in tag.lower() for tag in d.get("tags", []))
        ):
            results.append(d)
    
    return results


@router.post("/lineage/nodes")
async def create_lineage_node(node: LineageNodeCreate):
    """创建血缘节点"""
    if node.id in _lineage_nodes:
        raise HTTPException(status_code=400, detail="节点已存在")
    
    _lineage_nodes[node.id] = {
        "id": node.id,
        "name": node.name,
        "type": node.type,
        "created_at": datetime.now()
    }
    
    return {"message": "血缘节点创建成功", "id": node.id}


@router.post("/lineage/edges")
async def create_lineage_edge(edge: LineageEdgeCreate):
    """创建血缘边"""
    if edge.source not in _lineage_nodes:
        raise HTTPException(status_code=400, detail=f"源节点 {edge.source} 不存在")
    
    if edge.target not in _lineage_nodes:
        raise HTTPException(status_code=400, detail=f"目标节点 {edge.target} 不存在")
    
    _lineage_edges.append({
        "source": edge.source,
        "target": edge.target,
        "transformation": edge.transformation
    })
    
    return {"message": "血缘边创建成功"}


@router.get("/lineage")
async def get_lineage_graph():
    """获取血缘图"""
    return {
        "nodes": list(_lineage_nodes.values()),
        "edges": _lineage_edges
    }


@router.get("/lineage/{node_id}/upstream")
async def get_upstream(node_id: str):
    """获取上游血缘"""
    if node_id not in _lineage_nodes:
        raise HTTPException(status_code=404, detail="节点不存在")
    
    upstream = []
    visited = set()
    
    def traverse(current_id: str):
        if current_id in visited:
            return
        visited.add(current_id)
        
        for edge in _lineage_edges:
            if edge["target"] == current_id:
                if edge["source"] in _lineage_nodes:
                    upstream.append(_lineage_nodes[edge["source"]])
                    traverse(edge["source"])
    
    traverse(node_id)
    
    return {"node_id": node_id, "upstream": upstream}


@router.get("/lineage/{node_id}/downstream")
async def get_downstream(node_id: str):
    """获取下游血缘"""
    if node_id not in _lineage_nodes:
        raise HTTPException(status_code=404, detail="节点不存在")
    
    downstream = []
    visited = set()
    
    def traverse(current_id: str):
        if current_id in visited:
            return
        visited.add(current_id)
        
        for edge in _lineage_edges:
            if edge["source"] == current_id:
                if edge["target"] in _lineage_nodes:
                    downstream.append(_lineage_nodes[edge["target"]])
                    traverse(edge["target"])
    
    traverse(node_id)
    
    return {"node_id": node_id, "downstream": downstream}


@router.get("/export")
async def export_metadata():
    """导出元数据"""
    return {
        "dictionaries": _dictionaries,
        "lineage": {
            "nodes": _lineage_nodes,
            "edges": _lineage_edges
        },
        "exported_at": datetime.now()
    }


@router.post("/import")
async def import_metadata(metadata: dict[str, Any]):
    """导入元数据"""
    # 导入数据字典
    for key, value in metadata.get("dictionaries", {}).items():
        _dictionaries[key] = value
    
    # 导入血缘
    for node_id, node in metadata.get("lineage", {}).get("nodes", {}).items():
        _lineage_nodes[node_id] = node
    
    for edge in metadata.get("lineage", {}).get("edges", []):
        _lineage_edges.append(edge)
    
    return {"message": "元数据导入成功"}