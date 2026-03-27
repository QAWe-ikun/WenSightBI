"""
数据源探索Skill - 探索数据源，识别相关表和字段
"""

from typing import Any, Optional
from wensight_bi_core.skill.base import BaseSkill, SkillResult, SkillMetadata, SkillCategory, RiskLevel


class DataSourceExplorerSkill(BaseSkill):
    """
    数据源探索Skill
    
    功能：
    - 扫描数据源表结构
    - 根据需求匹配相关表
    - 识别字段映射关系
    - 推荐数据源配置
    """
    
    def __init__(self, connector_manager: Optional[Any] = None):
        metadata = SkillMetadata(
            name="datasource_explorer",
            description="探索数据源，识别与需求相关的表和字段",
            category=SkillCategory.DATASOURCE,
            risk_level=RiskLevel.LOW,
            requires_approval=True,
            requires_connector=True,
            tags=["datasource", "exploration", "schema"]
        )
        super().__init__(metadata)
        self._connector_manager = connector_manager
    
    def get_input_schema(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "requirement_analysis": {
                    "type": "object",
                    "description": "需求分析结果",
                    "properties": {
                        "subject_domain": {"type": "string"},
                        "dimensions": {"type": "array", "items": {"type": "string"}},
                        "metrics": {"type": "array", "items": {"type": "string"}}
                    }
                },
                "datasource_id": {
                    "type": "string",
                    "description": "数据源ID（可选，不提供则搜索所有数据源）"
                },
                "search_keywords": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "搜索关键词"
                }
            },
            "required": ["requirement_analysis"]
        }
    
    async def execute(self, **kwargs) -> SkillResult:
        requirement_analysis = kwargs.get("requirement_analysis", {})
        datasource_id = kwargs.get("datasource_id")
        search_keywords = kwargs.get("search_keywords", [])
        
        try:
            # 获取相关表
            tables = await self._find_relevant_tables(
                requirement_analysis,
                datasource_id,
                search_keywords
            )
            
            # 分析字段映射
            field_mappings = await self._analyze_field_mappings(
                tables,
                requirement_analysis
            )
            
            return SkillResult(
                success=True,
                data={
                    "datasource_id": datasource_id or "auto_detected",
                    "tables": tables,
                    "field_mappings": field_mappings,
                    "recommendations": self._generate_recommendations(tables, field_mappings)
                },
                metadata={
                    "skill": "datasource_explorer",
                    "tables_found": len(tables)
                }
            )
        except Exception as e:
            return SkillResult(
                success=False,
                error=f"数据源探索失败: {str(e)}"
            )
    
    async def _find_relevant_tables(
        self,
        requirement_analysis: dict[str, Any],
        datasource_id: Optional[str],
        search_keywords: list[str]
    ) -> list[dict[str, Any]]:
        """查找相关表"""
        
        subject_domain = requirement_analysis.get("subject_domain", "")
        dimensions = requirement_analysis.get("dimensions", [])
        metrics = requirement_analysis.get("metrics", [])
        
        # 构建搜索关键词
        all_keywords = search_keywords.copy()
        all_keywords.extend(dimensions)
        all_keywords.extend(metrics)
        all_keywords.append(subject_domain)
        
        # 模拟表发现（实际应从连接器获取）
        # 这里返回模拟数据
        tables = []
        
        # 根据主题域推荐表
        domain_tables = {
            "销售": [
                {
                    "name": "orders",
                    "description": "订单表",
                    "relevance": 0.95,
                    "columns": ["id", "customer_id", "amount", "order_date", "region_id", "status"]
                },
                {
                    "name": "order_items",
                    "description": "订单明细表",
                    "relevance": 0.85,
                    "columns": ["id", "order_id", "product_id", "quantity", "price"]
                },
                {
                    "name": "customers",
                    "description": "客户表",
                    "relevance": 0.80,
                    "columns": ["id", "name", "region", "level", "created_at"]
                }
            ],
            "财务": [
                {
                    "name": "finance_records",
                    "description": "财务记录表",
                    "relevance": 0.95,
                    "columns": ["id", "type", "amount", "date", "department"]
                },
                {
                    "name": "budgets",
                    "description": "预算表",
                    "relevance": 0.85,
                    "columns": ["id", "department", "amount", "year", "month"]
                }
            ],
            "运营": [
                {
                    "name": "user_events",
                    "description": "用户事件表",
                    "relevance": 0.95,
                    "columns": ["id", "user_id", "event_type", "event_time", "properties"]
                },
                {
                    "name": "page_views",
                    "description": "页面访问表",
                    "relevance": 0.85,
                    "columns": ["id", "user_id", "page", "duration", "visit_time"]
                }
            ]
        }
        
        # 获取相关表
        if subject_domain in domain_tables:
            tables = domain_tables[subject_domain]
        else:
            # 默认返回通用表
            tables = [
                {
                    "name": "data_table",
                    "description": "数据表",
                    "relevance": 0.70,
                    "columns": ["id", "name", "value", "date", "category"]
                }
            ]
        
        return tables
    
    async def _analyze_field_mappings(
        self,
        tables: list[dict[str, Any]],
        requirement_analysis: dict[str, Any]
    ) -> list[dict[str, Any]]:
        """分析字段映射"""
        
        dimensions = requirement_analysis.get("dimensions", [])
        metrics = requirement_analysis.get("metrics", [])
        
        mappings = []
        
        # 维度映射
        dimension_mapping_rules = {
            "时间": ["date", "time", "created_at", "order_date", "datetime"],
            "区域": ["region", "area", "province", "city", "location"],
            "产品": ["product", "item", "sku", "goods"],
            "客户": ["customer", "user", "client", "member"],
            "渠道": ["channel", "source", "platform"]
        }
        
        for dim in dimensions:
            possible_fields = dimension_mapping_rules.get(dim, [dim.lower()])
            for table in tables:
                for col in table.get("columns", []):
                    if any(pf in col.lower() for pf in possible_fields):
                        mappings.append({
                            "type": "dimension",
                            "name": dim,
                            "source_table": table["name"],
                            "source_column": col,
                            "confidence": 0.85
                        })
        
        # 指标映射
        metric_mapping_rules = {
            "销售额": ["amount", "sales", "revenue", "total"],
            "订单量": ["order_count", "count", "quantity", "orders"],
            "客户数": ["customer_count", "user_count", "clients"],
            "利润": ["profit", "margin", "earning"],
            "成本": ["cost", "expense", "spending"]
        }
        
        for metric in metrics:
            possible_fields = metric_mapping_rules.get(metric, [metric.lower()])
            for table in tables:
                for col in table.get("columns", []):
                    if any(pf in col.lower() for pf in possible_fields):
                        mappings.append({
                            "type": "metric",
                            "name": metric,
                            "source_table": table["name"],
                            "source_column": col,
                            "aggregation": "SUM" if metric in ["销售额", "利润", "成本"] else "COUNT",
                            "confidence": 0.85
                        })
        
        return mappings
    
    def _generate_recommendations(
        self,
        tables: list[dict[str, Any]],
        field_mappings: list[dict[str, Any]]
    ) -> dict[str, Any]:
        """生成推荐"""
        
        # 推荐主表
        primary_table = max(tables, key=lambda t: t.get("relevance", 0)) if tables else None
        
        # 推荐关联
        joins = []
        if len(tables) > 1:
            # 简单的关联推荐
            for i, table in enumerate(tables[1:], 1):
                joins.append({
                    "from_table": tables[0]["name"],
                    "to_table": table["name"],
                    "join_type": "LEFT JOIN",
                    "condition": f"{tables[0]['name']}.id = {table['name']}.{tables[0]['name']}_id"
                })
        
        return {
            "primary_table": primary_table["name"] if primary_table else None,
            "suggested_joins": joins,
            "confidence": 0.80
        }