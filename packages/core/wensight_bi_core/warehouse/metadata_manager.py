"""
元数据管理器 - 管理数据血缘、字典等
"""

from typing import Any, Optional
from enum import Enum
from datetime import datetime
from dataclasses import dataclass, field
import json


class MetadataType(str, Enum):
    """元数据类型"""
    TABLE = "table"
    COLUMN = "column"
    METRIC = "metric"
    REPORT = "report"
    DASHBOARD = "dashboard"
    ETL = "etl"


class LineageType(str, Enum):
    """血缘类型"""
    TABLE = "table"
    COLUMN = "column"
    METRIC = "metric"


@dataclass
class DataDictionary:
    """数据字典"""
    name: str
    description: str
    data_type: str
    is_nullable: bool = True
    default_value: Optional[Any] = None
    
    # 业务含义
    business_name: str = ""
    business_definition: str = ""
    business_rules: list[str] = field(default_factory=list)
    
    # 数据质量
    quality_rules: list[dict[str, Any]] = field(default_factory=list)
    
    # 示例值
    example_values: list[Any] = field(default_factory=list)
    
    # 来源
    source_system: str = ""
    source_table: str = ""
    source_column: str = ""
    
    # 责任人
    owner: str = ""
    stewards: list[str] = field(default_factory=list)
    
    # 标签
    tags: list[str] = field(default_factory=list)
    classification: str = ""  # 公开、内部、机密


@dataclass
class LineageNode:
    """血缘节点"""
    id: str
    name: str
    type: LineageType
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class LineageEdge:
    """血缘边"""
    source_id: str
    target_id: str
    transformation: str = ""  # 转换描述
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class LineageGraph:
    """血缘图"""
    nodes: list[LineageNode] = field(default_factory=list)
    edges: list[LineageEdge] = field(default_factory=list)
    
    def add_node(self, node: LineageNode) -> None:
        """添加节点"""
        self.nodes.append(node)
    
    def add_edge(self, edge: LineageEdge) -> None:
        """添加边"""
        self.edges.append(edge)
    
    def get_upstream(self, node_id: str, depth: int = -1) -> list[LineageNode]:
        """获取上游节点"""
        upstream = []
        visited = set()
        
        def traverse(current_id: str, current_depth: int):
            if depth > 0 and current_depth >= depth:
                return
            if current_id in visited:
                return
            visited.add(current_id)
            
            for edge in self.edges:
                if edge.target_id == current_id:
                    source_node = next(
                        (n for n in self.nodes if n.id == edge.source_id),
                        None
                    )
                    if source_node:
                        upstream.append(source_node)
                        traverse(edge.source_id, current_depth + 1)
        
        traverse(node_id, 0)
        return upstream
    
    def get_downstream(self, node_id: str, depth: int = -1) -> list[LineageNode]:
        """获取下游节点"""
        downstream = []
        visited = set()
        
        def traverse(current_id: str, current_depth: int):
            if depth > 0 and current_depth >= depth:
                return
            if current_id in visited:
                return
            visited.add(current_id)
            
            for edge in self.edges:
                if edge.source_id == current_id:
                    target_node = next(
                        (n for n in self.nodes if n.id == edge.target_id),
                        None
                    )
                    if target_node:
                        downstream.append(target_node)
                        traverse(edge.target_id, current_depth + 1)
        
        traverse(node_id, 0)
        return downstream
    
    def to_dict(self) -> dict[str, Any]:
        """转换为字典"""
        return {
            "nodes": [
                {
                    "id": n.id,
                    "name": n.name,
                    "type": n.type.value,
                    "metadata": n.metadata
                }
                for n in self.nodes
            ],
            "edges": [
                {
                    "source": e.source_id,
                    "target": e.target_id,
                    "transformation": e.transformation,
                    "metadata": e.metadata
                }
                for e in self.edges
            ]
        }


class MetadataManager:
    """
    元数据管理器
    
    功能：
    - 管理数据字典
    - 管理数据血缘
    - 管理元数据版本
    - 提供元数据搜索
    """
    
    def __init__(self):
        self._dictionaries: dict[str, DataDictionary] = {}
        self._lineage_graphs: dict[str, LineageGraph] = {}
        self._metadata_versions: dict[str, list[dict[str, Any]]] = {}
    
    # ==================== 数据字典管理 ====================
    
    def register_dictionary(self, dictionary: DataDictionary) -> str:
        """注册数据字典"""
        key = f"{dictionary.source_table}.{dictionary.name}"
        self._dictionaries[key] = dictionary
        return key
    
    def get_dictionary(self, table: str, column: str) -> Optional[DataDictionary]:
        """获取数据字典"""
        key = f"{table}.{column}"
        return self._dictionaries.get(key)
    
    def list_dictionaries(self, table: Optional[str] = None) -> list[DataDictionary]:
        """列出数据字典"""
        if table:
            return [
                d for d in self._dictionaries.values()
                if d.source_table == table
            ]
        return list(self._dictionaries.values())
    
    def search_dictionaries(self, keyword: str) -> list[DataDictionary]:
        """搜索数据字典"""
        keyword_lower = keyword.lower()
        results = []
        
        for d in self._dictionaries.values():
            if (
                keyword_lower in d.name.lower() or
                keyword_lower in d.business_name.lower() or
                keyword_lower in d.business_definition.lower() or
                keyword_lower in d.description.lower() or
                any(keyword_lower in tag.lower() for tag in d.tags)
            ):
                results.append(d)
        
        return results
    
    def update_dictionary(self, table: str, column: str, updates: dict[str, Any]) -> bool:
        """更新数据字典"""
        key = f"{table}.{column}"
        dictionary = self._dictionaries.get(key)
        
        if not dictionary:
            return False
        
        # 保存版本历史
        self._save_version(key, dictionary)
        
        # 更新字段
        for field_name, value in updates.items():
            if hasattr(dictionary, field_name):
                setattr(dictionary, field_name, value)
        
        return True
    
    # ==================== 血缘管理 ====================
    
    def create_lineage_graph(self, name: str) -> LineageGraph:
        """创建血缘图"""
        graph = LineageGraph()
        self._lineage_graphs[name] = graph
        return graph
    
    def get_lineage_graph(self, name: str) -> Optional[LineageGraph]:
        """获取血缘图"""
        return self._lineage_graphs.get(name)
    
    def add_table_lineage(
        self,
        graph_name: str,
        source_table: str,
        target_table: str,
        transformation: str = ""
    ) -> None:
        """添加表血缘"""
        graph = self._lineage_graphs.get(graph_name)
        if not graph:
            graph = self.create_lineage_graph(graph_name)
        
        # 添加节点
        source_node = LineageNode(
            id=f"table:{source_table}",
            name=source_table,
            type=LineageType.TABLE
        )
        target_node = LineageNode(
            id=f"table:{target_table}",
            name=target_table,
            type=LineageType.TABLE
        )
        
        graph.add_node(source_node)
        graph.add_node(target_node)
        
        # 添加边
        edge = LineageEdge(
            source_id=source_node.id,
            target_id=target_node.id,
            transformation=transformation
        )
        graph.add_edge(edge)
    
    def add_column_lineage(
        self,
        graph_name: str,
        source_table: str,
        source_column: str,
        target_table: str,
        target_column: str,
        transformation: str = ""
    ) -> None:
        """添加列血缘"""
        graph = self._lineage_graphs.get(graph_name)
        if not graph:
            graph = self.create_lineage_graph(graph_name)
        
        # 添加节点
        source_node = LineageNode(
            id=f"column:{source_table}.{source_column}",
            name=f"{source_table}.{source_column}",
            type=LineageType.COLUMN,
            metadata={"table": source_table, "column": source_column}
        )
        target_node = LineageNode(
            id=f"column:{target_table}.{target_column}",
            name=f"{target_table}.{target_column}",
            type=LineageType.COLUMN,
            metadata={"table": target_table, "column": target_column}
        )
        
        graph.add_node(source_node)
        graph.add_node(target_node)
        
        # 添加边
        edge = LineageEdge(
            source_id=source_node.id,
            target_id=target_node.id,
            transformation=transformation
        )
        graph.add_edge(edge)
    
    def get_table_upstream(self, graph_name: str, table_name: str) -> dict[str, Any]:
        """获取表上游血缘"""
        graph = self._lineage_graphs.get(graph_name)
        if not graph:
            return {}
        
        node_id = f"table:{table_name}"
        upstream = graph.get_upstream(node_id)
        
        return {
            "table": table_name,
            "upstream_tables": [n.name for n in upstream if n.type == LineageType.TABLE],
            "graph": graph.to_dict()
        }
    
    def get_table_downstream(self, graph_name: str, table_name: str) -> dict[str, Any]:
        """获取表下游血缘"""
        graph = self._lineage_graphs.get(graph_name)
        if not graph:
            return {}
        
        node_id = f"table:{table_name}"
        downstream = graph.get_downstream(node_id)
        
        return {
            "table": table_name,
            "downstream_tables": [n.name for n in downstream if n.type == LineageType.TABLE],
            "graph": graph.to_dict()
        }
    
    def get_column_lineage(
        self,
        graph_name: str,
        table: str,
        column: str
    ) -> dict[str, Any]:
        """获取列血缘"""
        graph = self._lineage_graphs.get(graph_name)
        if not graph:
            return {}
        
        node_id = f"column:{table}.{column}"
        upstream = graph.get_upstream(node_id)
        downstream = graph.get_downstream(node_id)
        
        return {
            "column": f"{table}.{column}",
            "upstream_columns": [n.name for n in upstream if n.type == LineageType.COLUMN],
            "downstream_columns": [n.name for n in downstream if n.type == LineageType.COLUMN]
        }
    
    # ==================== 版本管理 ====================
    
    def _save_version(self, key: str, data: Any) -> None:
        """保存版本"""
        if key not in self._metadata_versions:
            self._metadata_versions[key] = []
        
        self._metadata_versions[key].append({
            "timestamp": datetime.now().isoformat(),
            "data": data
        })
    
    def get_version_history(self, key: str) -> list[dict[str, Any]]:
        """获取版本历史"""
        return self._metadata_versions.get(key, [])
    
    # ==================== 导入导出 ====================
    
    def export_metadata(self) -> str:
        """导出元数据"""
        metadata = {
            "dictionaries": {},
            "lineage_graphs": {}
        }
        
        for key, d in self._dictionaries.items():
            metadata["dictionaries"][key] = {
                "name": d.name,
                "description": d.description,
                "data_type": d.data_type,
                "business_name": d.business_name,
                "business_definition": d.business_definition,
                "source_table": d.source_table,
                "source_column": d.source_column,
                "owner": d.owner,
                "tags": d.tags
            }
        
        for name, graph in self._lineage_graphs.items():
            metadata["lineage_graphs"][name] = graph.to_dict()
        
        return json.dumps(metadata, indent=2, ensure_ascii=False)
    
    def import_metadata(self, metadata_json: str) -> None:
        """导入元数据"""
        metadata = json.loads(metadata_json)
        
        for key, d in metadata.get("dictionaries", {}).items():
            dictionary = DataDictionary(
                name=d["name"],
                description=d.get("description", ""),
                data_type=d.get("data_type", "string"),
                business_name=d.get("business_name", ""),
                business_definition=d.get("business_definition", ""),
                source_table=d.get("source_table", ""),
                source_column=d.get("source_column", ""),
                owner=d.get("owner", ""),
                tags=d.get("tags", [])
            )
            self._dictionaries[key] = dictionary
        
        for name, graph_data in metadata.get("lineage_graphs", {}).items():
            graph = LineageGraph()
            
            for node_data in graph_data.get("nodes", []):
                node = LineageNode(
                    id=node_data["id"],
                    name=node_data["name"],
                    type=LineageType(node_data["type"]),
                    metadata=node_data.get("metadata", {})
                )
                graph.add_node(node)
            
            for edge_data in graph_data.get("edges", []):
                edge = LineageEdge(
                    source_id=edge_data["source"],
                    target_id=edge_data["target"],
                    transformation=edge_data.get("transformation", ""),
                    metadata=edge_data.get("metadata", {})
                )
                graph.add_edge(edge)
            
            self._lineage_graphs[name] = graph