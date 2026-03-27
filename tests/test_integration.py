"""
WenSightBI 集成测试
"""

import pytest
import asyncio
from datetime import datetime

# 核心模块测试
from wensight_bi_core.skill.base import BaseSkill, SkillMetadata, SkillCategory, RiskLevel, SkillResult
from wensight_bi_core.skill.registry import SkillRegistry
from wensight_bi_core.connector.base import BaseConnector, ConnectorConfig
from wensight_bi_core.warehouse.etl_engine import ETLEngine, ETLTask, ETLType
from wensight_bi_core.warehouse.modeling_engine import ModelingEngine, DimensionTable, FactTable, Column, GrainType
from wensight_bi_core.warehouse.metric_engine import MetricEngine, MetricDefinition, MetricType, AggregationType
from wensight_bi_core.warehouse.metadata_manager import MetadataManager, DataDictionary


class TestSkillRegistry:
    """Skill注册中心测试"""
    
    def test_register_skill(self):
        """测试注册Skill"""
        registry = SkillRegistry()
        
        metadata = SkillMetadata(
            name="test_skill",
            description="测试Skill",
            category=SkillCategory.QUERY,
            risk_level=RiskLevel.LOW
        )
        
        skill = BaseSkill(metadata)
        registry.register(skill)
        
        assert registry.get("test_skill") == skill
    
    def test_list_skills(self):
        """测试列出Skills"""
        registry = SkillRegistry()
        
        for i in range(3):
            metadata = SkillMetadata(
                name=f"skill_{i}",
                description=f"测试Skill {i}",
                category=SkillCategory.QUERY,
                risk_level=RiskLevel.LOW
            )
            registry.register(BaseSkill(metadata))
        
        skills = registry.list_all()
        assert len(skills) == 3


class TestModelingEngine:
    """建模引擎测试"""
    
    def test_create_dimension(self):
        """测试创建维度表"""
        engine = ModelingEngine()
        
        dim = DimensionTable(
            name="dim_customer",
            description="客户维度表",
            columns=[
                Column(name="id", data_type="INTEGER", is_primary_key=True),
                Column(name="name", data_type="VARCHAR(100)"),
                Column(name="email", data_type="VARCHAR(200)")
            ]
        )
        
        result = engine.create_dimension(dim)
        assert result == "dim_customer"
        
        retrieved = engine.get_dimension("dim_customer")
        assert retrieved is not None
        assert retrieved.name == "dim_customer"
    
    def test_create_fact(self):
        """测试创建事实表"""
        engine = ModelingEngine()
        
        fact = FactTable(
            name="fact_sales",
            description="销售事实表",
            grain=GrainType.TRANSACTION,
            columns=[
                Column(name="id", data_type="BIGINT", is_primary_key=True),
                Column(name="customer_id", data_type="INTEGER", is_foreign_key=True, foreign_key_table="dim_customer"),
                Column(name="amount", data_type="DECIMAL(12,2)")
            ],
            measures=["amount"]
        )
        
        result = engine.create_fact(fact)
        assert result == "fact_sales"
    
    def test_generate_ddl(self):
        """测试生成DDL"""
        engine = ModelingEngine()
        
        dim = DimensionTable(
            name="dim_product",
            description="产品维度表",
            columns=[
                Column(name="id", data_type="INTEGER", is_primary_key=True),
                Column(name="name", data_type="VARCHAR(200)")
            ]
        )
        engine.create_dimension(dim)
        
        ddl = engine.generate_schema_ddl()
        assert "CREATE TABLE dim_product" in ddl["dim_product"]
        assert "id INTEGER PRIMARY KEY" in ddl["dim_product"]


class TestMetricEngine:
    """指标引擎测试"""
    
    def test_register_metric(self):
        """测试注册指标"""
        engine = MetricEngine()
        
        metric = MetricDefinition(
            name="total_sales",
            display_name="总销售额",
            description="销售总金额",
            metric_type=MetricType.ATOMIC,
            aggregation=AggregationType.SUM,
            source_table="fact_sales",
            source_column="amount"
        )
        
        result = engine.register_metric(metric)
        assert result == "total_sales"
        
        retrieved = engine.get_metric("total_sales")
        assert retrieved is not None
        assert retrieved.display_name == "总销售额"
    
    def test_generate_metric_sql(self):
        """测试生成指标SQL"""
        engine = MetricEngine()
        
        metric = MetricDefinition(
            name="order_count",
            display_name="订单数",
            description="订单总数",
            metric_type=MetricType.ATOMIC,
            aggregation=AggregationType.COUNT,
            source_table="orders",
            source_column="id"
        )
        engine.register_metric(metric)
        
        sql = engine.generate_metric_sql("order_count")
        assert "COUNT(id)" in sql
        assert "FROM orders" in sql


class TestMetadataManager:
    """元数据管理器测试"""
    
    def test_register_dictionary(self):
        """测试注册数据字典"""
        manager = MetadataManager()
        
        dictionary = DataDictionary(
            name="customer_id",
            description="客户ID",
            data_type="INTEGER",
            business_name="客户编号",
            business_definition="唯一标识客户的编号",
            source_table="customers",
            source_column="id"
        )
        
        result = manager.register_dictionary(dictionary)
        assert "customers.customer_id" == result
    
    def test_search_dictionaries(self):
        """测试搜索数据字典"""
        manager = MetadataManager()
        
        for i in range(3):
            dictionary = DataDictionary(
                name=f"field_{i}",
                description=f"字段{i}",
                data_type="VARCHAR(100)",
                business_name=f"业务字段{i}",
                source_table="test_table",
                source_column=f"field_{i}"
            )
            manager.register_dictionary(dictionary)
        
        results = manager.search_dictionaries("字段")
        assert len(results) == 3
    
    def test_lineage_graph(self):
        """测试血缘图"""
        manager = MetadataManager()
        
        # 创建血缘图
        graph = manager.create_lineage_graph("test_graph")
        
        # 添加表血缘
        manager.add_table_lineage(
            "test_graph",
            "source_table",
            "target_table",
            "ETL转换"
        )
        
        # 获取上游
        upstream = manager.get_table_upstream("test_graph", "target_table")
        assert "source_table" in upstream["upstream_tables"]


class TestETLEngine:
    """ETL引擎测试"""
    
    @pytest.mark.asyncio
    async def test_submit_task(self):
        """测试提交任务"""
        engine = ETLEngine()
        
        task = ETLTask(
            id="test_task_1",
            name="测试ETL任务",
            type=ETLType.FULL,
            source_config={"datasource_id": "source", "tables": ["orders"]},
            target_config={"datasource_id": "target", "table_name": "fact_orders"}
        )
        
        result = await engine.submit_task(task)
        assert result == "test_task_1"
        
        status = engine.get_task_status("test_task_1")
        assert status is not None
        assert status.name == "测试ETL任务"


# 运行测试
if __name__ == "__main__":
    pytest.main([__file__, "-v"])