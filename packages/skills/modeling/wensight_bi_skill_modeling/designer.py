"""
建模设计Skill - 设计维度表和事实表
"""

from typing import Any, Optional
from wensight_bi_core.skill.base import BaseSkill, SkillResult, SkillMetadata, SkillCategory, RiskLevel


class ModelingDesignerSkill(BaseSkill):
    """
    建模设计Skill
    
    功能：
    - 设计维度表（dim_）
    - 设计事实表（fact_）
    - 生成DDL语句
    - 设计指标定义
    """
    
    def __init__(self, llm_client: Optional[Any] = None):
        metadata = SkillMetadata(
            name="modeling_designer",
            description="设计数据仓库模型，包括维度表、事实表和指标定义",
            category=SkillCategory.MODELING,
            risk_level=RiskLevel.MEDIUM,
            requires_approval=True,
            tags=["modeling", "dimension", "fact", "ddl"]
        )
        super().__init__(metadata)
        self._llm_client = llm_client
    
    def get_input_schema(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "requirement_analysis": {
                    "type": "object",
                    "description": "需求分析结果"
                },
                "datasource_analysis": {
                    "type": "object",
                    "description": "数据源分析结果"
                },
                "modeling_style": {
                    "type": "string",
                    "enum": ["kimball", "inmon", "hybrid"],
                    "default": "kimball",
                    "description": "建模风格"
                }
            },
            "required": ["requirement_analysis", "datasource_analysis"]
        }
    
    async def execute(self, **kwargs) -> SkillResult:
        requirement_analysis = kwargs.get("requirement_analysis", {})
        datasource_analysis = kwargs.get("datasource_analysis", {})
        modeling_style = kwargs.get("modeling_style", "kimball")
        
        try:
            # 设计维度表
            dimension_tables = self._design_dimension_tables(
                requirement_analysis,
                datasource_analysis
            )
            
            # 设计事实表
            fact_tables = self._design_fact_tables(
                requirement_analysis,
                datasource_analysis,
                dimension_tables
            )
            
            # 设计指标
            metrics = self._design_metrics(
                requirement_analysis,
                fact_tables
            )
            
            # 生成DDL
            ddl_statements = self._generate_ddl(dimension_tables, fact_tables)
            
            return SkillResult(
                success=True,
                data={
                    "modeling_style": modeling_style,
                    "dimension_tables": dimension_tables,
                    "fact_tables": fact_tables,
                    "metrics": metrics,
                    "ddl": ddl_statements
                },
                metadata={
                    "skill": "modeling_designer",
                    "dimension_count": len(dimension_tables),
                    "fact_count": len(fact_tables),
                    "metric_count": len(metrics)
                }
            )
        except Exception as e:
            return SkillResult(
                success=False,
                error=f"建模设计失败: {str(e)}"
            )
    
    def _design_dimension_tables(
        self,
        requirement_analysis: dict[str, Any],
        datasource_analysis: dict[str, Any]
    ) -> list[dict[str, Any]]:
        """设计维度表"""
        
        dimensions = requirement_analysis.get("dimensions", [])
        tables = datasource_analysis.get("tables", [])
        
        dimension_tables = []
        
        # 维度表模板
        dimension_templates = {
            "时间": {
                "name": "dim_date",
                "description": "时间维度表",
                "columns": [
                    {"name": "id", "type": "INTEGER", "primary_key": True, "description": "日期ID (YYYYMMDD)"},
                    {"name": "date", "type": "DATE", "description": "日期"},
                    {"name": "year", "type": "INTEGER", "description": "年"},
                    {"name": "quarter", "type": "INTEGER", "description": "季度"},
                    {"name": "month", "type": "INTEGER", "description": "月"},
                    {"name": "week", "type": "INTEGER", "description": "周"},
                    {"name": "day", "type": "INTEGER", "description": "日"},
                    {"name": "weekday", "type": "INTEGER", "description": "星期几"},
                    {"name": "is_weekend", "type": "BOOLEAN", "description": "是否周末"},
                    {"name": "is_holiday", "type": "BOOLEAN", "description": "是否节假日"}
                ]
            },
            "区域": {
                "name": "dim_region",
                "description": "区域维度表",
                "columns": [
                    {"name": "id", "type": "INTEGER", "primary_key": True, "description": "区域ID"},
                    {"name": "region_code", "type": "VARCHAR(20)", "description": "区域编码"},
                    {"name": "region_name", "type": "VARCHAR(100)", "description": "区域名称"},
                    {"name": "province", "type": "VARCHAR(50)", "description": "省份"},
                    {"name": "city", "type": "VARCHAR(50)", "description": "城市"},
                    {"name": "level", "type": "INTEGER", "description": "区域级别"}
                ]
            },
            "产品": {
                "name": "dim_product",
                "description": "产品维度表",
                "columns": [
                    {"name": "id", "type": "INTEGER", "primary_key": True, "description": "产品ID"},
                    {"name": "product_code", "type": "VARCHAR(50)", "description": "产品编码"},
                    {"name": "product_name", "type": "VARCHAR(200)", "description": "产品名称"},
                    {"name": "category_id", "type": "INTEGER", "description": "分类ID"},
                    {"name": "category_name", "type": "VARCHAR(100)", "description": "分类名称"},
                    {"name": "brand", "type": "VARCHAR(100)", "description": "品牌"},
                    {"name": "price", "type": "DECIMAL(10,2)", "description": "价格"}
                ]
            },
            "客户": {
                "name": "dim_customer",
                "description": "客户维度表",
                "columns": [
                    {"name": "id", "type": "INTEGER", "primary_key": True, "description": "客户ID"},
                    {"name": "customer_code", "type": "VARCHAR(50)", "description": "客户编码"},
                    {"name": "customer_name", "type": "VARCHAR(200)", "description": "客户名称"},
                    {"name": "level", "type": "VARCHAR(20)", "description": "客户等级"},
                    {"name": "region_id", "type": "INTEGER", "description": "所属区域ID"},
                    {"name": "created_at", "type": "TIMESTAMP", "description": "创建时间"}
                ]
            }
        }
        
        # 根据需求维度生成维度表
        for dim in dimensions:
            if dim in dimension_templates:
                dimension_tables.append(dimension_templates[dim])
            else:
                # 生成通用维度表
                dimension_tables.append({
                    "name": f"dim_{dim.lower()}",
                    "description": f"{dim}维度表",
                    "columns": [
                        {"name": "id", "type": "INTEGER", "primary_key": True, "description": f"{dim}ID"},
                        {"name": "code", "type": "VARCHAR(50)", "description": "编码"},
                        {"name": "name", "type": "VARCHAR(200)", "description": "名称"}
                    ]
                })
        
        return dimension_tables
    
    def _design_fact_tables(
        self,
        requirement_analysis: dict[str, Any],
        datasource_analysis: dict[str, Any],
        dimension_tables: list[dict[str, Any]]
    ) -> list[dict[str, Any]]:
        """设计事实表"""
        
        subject_domain = requirement_analysis.get("subject_domain", "通用")
        metrics = requirement_analysis.get("metrics", [])
        
        # 事实表模板
        fact_templates = {
            "销售": {
                "name": "fact_sales",
                "description": "销售事实表",
                "columns": [
                    {"name": "id", "type": "BIGINT", "primary_key": True, "description": "主键"},
                    {"name": "date_id", "type": "INTEGER", "foreign_key": "dim_date.id", "description": "日期ID"},
                    {"name": "region_id", "type": "INTEGER", "foreign_key": "dim_region.id", "description": "区域ID"},
                    {"name": "product_id", "type": "INTEGER", "foreign_key": "dim_product.id", "description": "产品ID"},
                    {"name": "customer_id", "type": "INTEGER", "foreign_key": "dim_customer.id", "description": "客户ID"},
                    {"name": "sales_amount", "type": "DECIMAL(12,2)", "description": "销售金额"},
                    {"name": "quantity", "type": "INTEGER", "description": "数量"},
                    {"name": "profit", "type": "DECIMAL(12,2)", "description": "利润"},
                    {"name": "cost", "type": "DECIMAL(12,2)", "description": "成本"}
                ]
            },
            "财务": {
                "name": "fact_finance",
                "description": "财务事实表",
                "columns": [
                    {"name": "id", "type": "BIGINT", "primary_key": True, "description": "主键"},
                    {"name": "date_id", "type": "INTEGER", "foreign_key": "dim_date.id", "description": "日期ID"},
                    {"name": "department_id", "type": "INTEGER", "description": "部门ID"},
                    {"name": "amount", "type": "DECIMAL(12,2)", "description": "金额"},
                    {"name": "type", "type": "VARCHAR(50)", "description": "类型"}
                ]
            },
            "运营": {
                "name": "fact_operation",
                "description": "运营事实表",
                "columns": [
                    {"name": "id", "type": "BIGINT", "primary_key": True, "description": "主键"},
                    {"name": "date_id", "type": "INTEGER", "foreign_key": "dim_date.id", "description": "日期ID"},
                    {"name": "user_id", "type": "INTEGER", "description": "用户ID"},
                    {"name": "event_type", "type": "VARCHAR(50)", "description": "事件类型"},
                    {"name": "count", "type": "INTEGER", "description": "次数"}
                ]
            }
        }
        
        # 获取事实表
        if subject_domain in fact_templates:
            fact_table = fact_templates[subject_domain]
        else:
            # 生成通用事实表
            fact_table = {
                "name": f"fact_{subject_domain.lower()}",
                "description": f"{subject_domain}事实表",
                "columns": [
                    {"name": "id", "type": "BIGINT", "primary_key": True, "description": "主键"},
                    {"name": "date_id", "type": "INTEGER", "foreign_key": "dim_date.id", "description": "日期ID"}
                ]
            }
            
            # 添加度量列
            for metric in metrics:
                col_name = metric.lower().replace(" ", "_")
                fact_table["columns"].append({
                    "name": col_name,
                    "type": "DECIMAL(12,2)",
                    "description": metric
                })
        
        return [fact_table]
    
    def _design_metrics(
        self,
        requirement_analysis: dict[str, Any],
        fact_tables: list[dict[str, Any]]
    ) -> list[dict[str, Any]]:
        """设计指标"""
        
        metrics_input = requirement_analysis.get("metrics", [])
        metrics = []
        
        for metric_name in metrics_input:
            # 原子指标
            metric = {
                "name": metric_name,
                "type": "atomic",
                "description": f"{metric_name}指标",
                "calculation": {
                    "function": "SUM" if "额" in metric_name or "量" in metric_name else "COUNT",
                    "field": metric_name.lower().replace(" ", "_")
                },
                "dimensions": requirement_analysis.get("dimensions", [])
            }
            
            metrics.append(metric)
            
            # 添加派生指标
            if metric_name == "销售额":
                metrics.append({
                    "name": "环比销售额",
                    "type": "derived",
                    "description": "销售额环比",
                    "calculation": {
                        "function": "LAG",
                        "field": "sales_amount",
                        "period": 1
                    }
                })
                metrics.append({
                    "name": "同比增长率",
                    "type": "derived",
                    "description": "销售额同比增长率",
                    "calculation": {
                        "formula": "(current - last_year) / last_year * 100"
                    }
                })
        
        return metrics
    
    def _generate_ddl(
        self,
        dimension_tables: list[dict[str, Any]],
        fact_tables: list[dict[str, Any]]
    ) -> dict[str, str]:
        """生成DDL语句"""
        
        ddl = {}
        
        # 维度表DDL
        for dim in dimension_tables:
            table_name = dim["name"]
            columns = []
            
            for col in dim["columns"]:
                col_def = f"    {col['name']} {col['type']}"
                if col.get("primary_key"):
                    col_def += " PRIMARY KEY"
                col_def += f" -- {col.get('description', '')}"
                columns.append(col_def)
            
            ddl[table_name] = f"""-- {dim['description']}
CREATE TABLE {table_name} (
{',\n'.join(columns)}
);

COMMENT ON TABLE {table_name} IS '{dim['description']}';
"""
        
        # 事实表DDL
        for fact in fact_tables:
            table_name = fact["name"]
            columns = []
            foreign_keys = []
            
            for col in fact["columns"]:
                col_def = f"    {col['name']} {col['type']}"
                if col.get("primary_key"):
                    col_def += " PRIMARY KEY"
                col_def += f" -- {col.get('description', '')}"
                columns.append(col_def)
                
                if col.get("foreign_key"):
                    fk_table, fk_col = col["foreign_key"].split(".")
                    foreign_keys.append(
                        f"    FOREIGN KEY ({col['name']}) REFERENCES {fk_table}({fk_col})"
                    )
            
            all_columns = columns + foreign_keys
            
            ddl[table_name] = f"""-- {fact['description']}
CREATE TABLE {table_name} (
{',\n'.join(all_columns)}
);

COMMENT ON TABLE {table_name} IS '{fact['description']}';
"""
        
        return ddl