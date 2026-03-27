"""
ETL生成Skill - 生成ETL脚本
"""

from typing import Any, Optional
from wensight_bi_core.skill.base import BaseSkill, SkillResult, SkillMetadata, SkillCategory, RiskLevel


class ETLGeneratorSkill(BaseSkill):
    """
    ETL生成Skill
    
    功能：
    - 生成抽取脚本（Extract）
    - 生成转换脚本（Transform）
    - 生成加载脚本（Load）
    - 生成调度配置
    """
    
    def __init__(self, llm_client: Optional[Any] = None):
        metadata = SkillMetadata(
            name="etl_generator",
            description="生成ETL脚本，包括抽取、转换、加载三个阶段",
            category=SkillCategory.ETL,
            risk_level=RiskLevel.MEDIUM,
            requires_approval=True,
            tags=["etl", "extract", "transform", "load"]
        )
        super().__init__(metadata)
        self._llm_client = llm_client
    
    def get_input_schema(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "source_config": {
                    "type": "object",
                    "description": "源数据配置",
                    "properties": {
                        "datasource_id": {"type": "string"},
                        "tables": {"type": "array", "items": {"type": "string"}}
                    }
                },
                "target_config": {
                    "type": "object",
                    "description": "目标数据配置",
                    "properties": {
                        "datasource_id": {"type": "string"},
                        "table_name": {"type": "string"}
                    }
                },
                "modeling_result": {
                    "type": "object",
                    "description": "建模结果"
                },
                "etl_type": {
                    "type": "string",
                    "enum": ["full", "incremental", "realtime"],
                    "default": "incremental",
                    "description": "ETL类型"
                },
                "schedule": {
                    "type": "object",
                    "description": "调度配置",
                    "properties": {
                        "frequency": {"type": "string"},
                        "time": {"type": "string"}
                    }
                }
            },
            "required": ["source_config", "target_config", "modeling_result"]
        }
    
    async def execute(self, **kwargs) -> SkillResult:
        source_config = kwargs.get("source_config", {})
        target_config = kwargs.get("target_config", {})
        modeling_result = kwargs.get("modeling_result", {})
        etl_type = kwargs.get("etl_type", "incremental")
        schedule = kwargs.get("schedule", {})
        
        try:
            # 生成抽取脚本
            extract_script = self._generate_extract_script(
                source_config,
                modeling_result,
                etl_type
            )
            
            # 生成转换脚本
            transform_script = self._generate_transform_script(
                source_config,
                modeling_result
            )
            
            # 生成加载脚本
            load_script = self._generate_load_script(
                target_config,
                modeling_result,
                etl_type
            )
            
            # 生成调度配置
            schedule_config = self._generate_schedule_config(schedule, etl_type)
            
            # 生成完整ETL脚本
            full_script = self._generate_full_script(
                extract_script,
                transform_script,
                load_script
            )
            
            return SkillResult(
                success=True,
                data={
                    "etl_type": etl_type,
                    "extract": extract_script,
                    "transform": transform_script,
                    "load": load_script,
                    "schedule": schedule_config,
                    "full_script": full_script
                },
                metadata={
                    "skill": "etl_generator",
                    "source_tables": source_config.get("tables", []),
                    "target_table": target_config.get("table_name")
                }
            )
        except Exception as e:
            return SkillResult(
                success=False,
                error=f"ETL生成失败: {str(e)}"
            )
    
    def _generate_extract_script(
        self,
        source_config: dict[str, Any],
        modeling_result: dict[str, Any],
        etl_type: str
    ) -> dict[str, Any]:
        """生成抽取脚本"""
        
        tables = source_config.get("tables", [])
        datasource_id = source_config.get("datasource_id", "default")
        
        scripts = {}
        
        for table in tables:
            if etl_type == "incremental":
                scripts[table] = {
                    "type": "incremental",
                    "sql": f"""-- 增量抽取: {table}
SELECT *
FROM {table}
WHERE updated_at > :last_extract_time
  AND updated_at <= :current_time;
""",
                    "params": {
                        "last_extract_time": "上次抽取时间",
                        "current_time": "当前时间"
                    },
                    "python": f'''# 增量抽取脚本: {table}
import pandas as pd
from datetime import datetime

def extract_{table}(conn, last_extract_time: datetime):
    """增量抽取{table}数据"""
    query = f"""
        SELECT *
        FROM {table}
        WHERE updated_at > :last_extract_time
    """
    df = pd.read_sql(query, conn, params={{"last_extract_time": last_extract_time}})
    return df

if __name__ == "__main__":
    # 连接源数据库
    # conn = create_connection("{datasource_id}")
    # df = extract_{table}(conn, last_extract_time)
    pass
'''
                }
            else:
                scripts[table] = {
                    "type": "full",
                    "sql": f"""-- 全量抽取: {table}
SELECT *
FROM {table};
""",
                    "python": f'''# 全量抽取脚本: {table}
import pandas as pd

def extract_{table}(conn):
    """全量抽取{table}数据"""
    query = "SELECT * FROM {table}"
    df = pd.read_sql(query, conn)
    return df
'''
                }
        
        return {
            "datasource_id": datasource_id,
            "scripts": scripts
        }
    
    def _generate_transform_script(
        self,
        source_config: dict[str, Any],
        modeling_result: dict[str, Any]
    ) -> dict[str, Any]:
        """生成转换脚本"""
        
        dimension_tables = modeling_result.get("dimension_tables", [])
        fact_tables = modeling_result.get("fact_tables", [])
        
        transform_rules = []
        
        # 维度表转换规则
        for dim in dimension_tables:
            table_name = dim["name"]
            transform_rules.append({
                "target_table": table_name,
                "type": "dimension",
                "rules": [
                    "去除重复记录",
                    "处理空值（填充默认值或标记）",
                    "标准化编码格式",
                    "生成代理键"
                ],
                "script": f'''# 转换脚本: {table_name}
import pandas as pd

def transform_{table_name}(df: pd.DataFrame) -> pd.DataFrame:
    """转换{table_name}维度数据"""
    # 去重
    df = df.drop_duplicates()
    
    # 处理空值
    df = df.fillna({{"name": "未知", "code": "N/A"}})
    
    # 生成代理键
    df["id"] = range(1, len(df) + 1)
    
    return df
'''
            })
        
        # 事实表转换规则
        for fact in fact_tables:
            table_name = fact["name"]
            transform_rules.append({
                "target_table": table_name,
                "type": "fact",
                "rules": [
                    "数据清洗（去除无效记录）",
                    "数据验证（金额>0等）",
                    "关联维度表获取代理键",
                    "计算派生指标"
                ],
                "script": f'''# 转换脚本: {table_name}
import pandas as pd

def transform_{table_name}(df: pd.DataFrame, dim_date, dim_region) -> pd.DataFrame:
    """转换{table_name}事实数据"""
    # 数据清洗
    df = df[df["amount"] > 0]
    
    # 关联维度
    df = df.merge(dim_date[["id", "date"]], on="date", how="left")
    df = df.rename(columns={{"id": "date_id"}})
    
    df = df.merge(dim_region[["id", "region_code"]], on="region_code", how="left")
    df = df.rename(columns={{"id": "region_id"}})
    
    # 计算派生指标
    df["profit"] = df["amount"] - df["cost"]
    
    return df
'''
            })
        
        return {
            "rules": transform_rules,
            "data_quality_checks": [
                {"name": "完整性检查", "description": "检查必填字段是否为空"},
                {"name": "一致性检查", "description": "检查外键关联是否有效"},
                {"name": "准确性检查", "description": "检查数值范围是否合理"}
            ]
        }
    
    def _generate_load_script(
        self,
        target_config: dict[str, Any],
        modeling_result: dict[str, Any],
        etl_type: str
    ) -> dict[str, Any]:
        """生成加载脚本"""
        
        datasource_id = target_config.get("datasource_id", "warehouse")
        fact_tables = modeling_result.get("fact_tables", [])
        
        load_scripts = {}
        
        for fact in fact_tables:
            table_name = fact["name"]
            
            if etl_type == "incremental":
                load_scripts[table_name] = {
                    "type": "upsert",
                    "strategy": "增量更新",
                    "script": f'''# 加载脚本: {table_name}
import pandas as pd
from sqlalchemy import create_engine

def load_{table_name}(df: pd.DataFrame, engine):
    """增量加载{table_name}数据"""
    # 使用upsert策略
    # 1. 先删除已存在的记录
    # 2. 插入新记录
    
    existing_ids = df["source_id"].tolist()
    
    with engine.begin() as conn:
        # 删除已存在记录
        conn.execute(f"DELETE FROM {table_name} WHERE source_id IN :ids", {{"ids": tuple(existing_ids)}})
        
        # 插入新记录
        df.to_sql("{table_name}", conn, if_exists="append", index=False)
    
    return len(df)
'''
                }
            else:
                load_scripts[table_name] = {
                    "type": "truncate_load",
                    "strategy": "全量覆盖",
                    "script": f'''# 加载脚本: {table_name}
import pandas as pd
from sqlalchemy import create_engine

def load_{table_name}(df: pd.DataFrame, engine):
    """全量加载{table_name}数据"""
    with engine.begin() as conn:
        # 清空目标表
        conn.execute(f"TRUNCATE TABLE {table_name}")
        
        # 插入数据
        df.to_sql("{table_name}", conn, if_exists="append", index=False)
    
    return len(df)
'''
                }
        
        return {
            "datasource_id": datasource_id,
            "scripts": load_scripts
        }
    
    def _generate_schedule_config(
        self,
        schedule: dict[str, Any],
        etl_type: str
    ) -> dict[str, Any]:
        """生成调度配置"""
        
        frequency = schedule.get("frequency", "daily")
        time = schedule.get("time", "02:00")
        
        # Airflow DAG配置
        airflow_config = f'''# Airflow DAG配置
from airflow import DAG
from airflow.operators.python import PythonOperator
from datetime import datetime, timedelta

default_args = {{
    'owner': 'wensight_bi',
    'depends_on_past': False,
    'start_date': datetime(2024, 1, 1),
    'retries': 3,
    'retry_delay': timedelta(minutes=5),
}}

dag = DAG(
    'etl_sales_pipeline',
    default_args=default_args,
    schedule_interval='{self._get_cron_expression(frequency, time)}',
    catchup=False
)

extract_task = PythonOperator(
    task_id='extract_data',
    python_callable=extract_data,
    dag=dag
)

transform_task = PythonOperator(
    task_id='transform_data',
    python_callable=transform_data,
    dag=dag
)

load_task = PythonOperator(
    task_id='load_data',
    python_callable=load_data,
    dag=dag
)

extract_task >> transform_task >> load_task
'''
        
        return {
            "scheduler": "airflow",
            "frequency": frequency,
            "time": time,
            "cron": self._get_cron_expression(frequency, time),
            "airflow_dag": airflow_config,
            "retry_policy": {
                "max_retries": 3,
                "retry_delay_minutes": 5
            },
            "alert_config": {
                "on_failure": True,
                "on_success": False,
                "channels": ["email", "slack"]
            }
        }
    
    def _get_cron_expression(self, frequency: str, time: str) -> str:
        """获取Cron表达式"""
        hour, minute = time.split(":")
        
        cron_map = {
            "hourly": f"{minute} * * * *",
            "daily": f"{minute} {hour} * * *",
            "weekly": f"{minute} {hour} * * 0",
            "monthly": f"{minute} {hour} 1 * *"
        }
        
        return cron_map.get(frequency, f"{minute} {hour} * * *")
    
    def _generate_full_script(
        self,
        extract_script: dict[str, Any],
        transform_script: dict[str, Any],
        load_script: dict[str, Any]
    ) -> str:
        """生成完整ETL脚本"""
        
        return f'''#!/usr/bin/env python3
"""
WenSightBI ETL Pipeline
自动生成的ETL脚本
"""

import pandas as pd
from sqlalchemy import create_engine
from datetime import datetime
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 数据库连接配置
SOURCE_DB = "postgresql://user:pass@source-host:5432/source_db"
TARGET_DB = "postgresql://user:pass@target-host:5432/warehouse"

def extract_data(extract_time: datetime = None):
    """抽取数据"""
    logger.info("开始抽取数据...")
    # TODO: 实现抽取逻辑
    pass

def transform_data(df: pd.DataFrame):
    """转换数据"""
    logger.info("开始转换数据...")
    # TODO: 实现转换逻辑
    pass

def load_data(df: pd.DataFrame):
    """加载数据"""
    logger.info("开始加载数据...")
    # TODO: 实现加载逻辑
    pass

def main():
    """主函数"""
    logger.info("ETL Pipeline 开始执行")
    
    try:
        # 1. 抽取
        df = extract_data()
        
        # 2. 转换
        df = transform_data(df)
        
        # 3. 加载
        load_data(df)
        
        logger.info("ETL Pipeline 执行成功")
        
    except Exception as e:
        logger.error(f"ETL Pipeline 执行失败: {{e}}")
        raise

if __name__ == "__main__":
    main()
'''