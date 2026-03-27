"""
ETL引擎 - 执行ETL任务
"""

from typing import Any, Optional
from enum import Enum
from datetime import datetime
from dataclasses import dataclass, field
import asyncio
import logging

logger = logging.getLogger(__name__)


class ETLStatus(str, Enum):
    """ETL任务状态"""
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    CANCELLED = "cancelled"


class ETLType(str, Enum):
    """ETL类型"""
    FULL = "full"           # 全量加载
    INCREMENTAL = "incremental"  # 增量加载
    REALTIME = "realtime"   # 实时加载


@dataclass
class ETLTask:
    """ETL任务"""
    id: str
    name: str
    type: ETLType
    status: ETLStatus = ETLStatus.PENDING
    
    # 配置
    source_config: dict[str, Any] = field(default_factory=dict)
    target_config: dict[str, Any] = field(default_factory=dict)
    transform_config: dict[str, Any] = field(default_factory=dict)
    
    # 执行信息
    started_at: Optional[datetime] = None
    finished_at: Optional[datetime] = None
    duration_seconds: Optional[float] = None
    
    # 统计
    records_extracted: int = 0
    records_transformed: int = 0
    records_loaded: int = 0
    records_failed: int = 0
    
    # 错误信息
    error_message: Optional[str] = None
    error_stack: Optional[str] = None
    
    # 重试
    retry_count: int = 0
    max_retries: int = 3


@dataclass
class ETLResult:
    """ETL执行结果"""
    task_id: str
    success: bool
    status: ETLStatus
    records_processed: int
    duration_seconds: float
    error: Optional[str] = None
    details: dict[str, Any] = field(default_factory=dict)


class ETLEngine:
    """
    ETL引擎
    
    功能：
    - 执行ETL任务
    - 管理任务队列
    - 监控任务状态
    - 支持重试机制
    """
    
    def __init__(self, connector_manager: Optional[Any] = None):
        self._connector_manager = connector_manager
        self._tasks: dict[str, ETLTask] = {}
        self._running = False
        self._queue: asyncio.Queue = asyncio.Queue()
    
    async def submit_task(self, task: ETLTask) -> str:
        """提交ETL任务"""
        self._tasks[task.id] = task
        await self._queue.put(task)
        logger.info(f"ETL任务已提交: {task.id} - {task.name}")
        return task.id
    
    async def execute_task(self, task_id: str) -> ETLResult:
        """执行ETL任务"""
        task = self._tasks.get(task_id)
        if not task:
            return ETLResult(
                task_id=task_id,
                success=False,
                status=ETLStatus.FAILED,
                records_processed=0,
                duration_seconds=0,
                error="任务不存在"
            )
        
        task.status = ETLStatus.RUNNING
        task.started_at = datetime.now()
        
        try:
            # 1. 抽取
            extracted_data = await self._extract(task)
            task.records_extracted = len(extracted_data)
            
            # 2. 转换
            transformed_data = await self._transform(task, extracted_data)
            task.records_transformed = len(transformed_data)
            
            # 3. 加载
            loaded_count = await self._load(task, transformed_data)
            task.records_loaded = loaded_count
            
            # 完成
            task.status = ETLStatus.SUCCESS
            task.finished_at = datetime.now()
            task.duration_seconds = (task.finished_at - task.started_at).total_seconds()
            
            return ETLResult(
                task_id=task_id,
                success=True,
                status=ETLStatus.SUCCESS,
                records_processed=loaded_count,
                duration_seconds=task.duration_seconds
            )
            
        except Exception as e:
            task.status = ETLStatus.FAILED
            task.error_message = str(e)
            task.finished_at = datetime.now()
            task.duration_seconds = (task.finished_at - task.started_at).total_seconds()
            
            logger.error(f"ETL任务执行失败: {task_id} - {e}")
            
            return ETLResult(
                task_id=task_id,
                success=False,
                status=ETLStatus.FAILED,
                records_processed=task.records_loaded,
                duration_seconds=task.duration_seconds,
                error=str(e)
            )
    
    async def _extract(self, task: ETLTask) -> list[dict[str, Any]]:
        """抽取数据"""
        logger.info(f"开始抽取数据: {task.id}")
        
        source_config = task.source_config
        datasource_id = source_config.get("datasource_id")
        tables = source_config.get("tables", [])
        query = source_config.get("query")
        
        # 如果有自定义查询，使用查询
        if query:
            # 执行查询
            # result = await self._connector_manager.execute_query(datasource_id, query)
            # return result.rows
            pass
        
        # 否则从表中抽取
        all_data = []
        for table in tables:
            # 构建查询
            extract_query = f"SELECT * FROM {table}"
            
            # 增量抽取
            if task.type == ETLType.INCREMENTAL:
                last_extract_time = source_config.get("last_extract_time")
                if last_extract_time:
                    extract_query += f" WHERE updated_at > '{last_extract_time}'"
            
            # 执行查询
            # result = await self._connector_manager.execute_query(datasource_id, extract_query)
            # all_data.extend(result.rows)
            
            # 模拟数据
            all_data.extend([
                {"id": i, "name": f"record_{i}", "value": i * 100}
                for i in range(100)
            ])
        
        logger.info(f"抽取完成: {len(all_data)} 条记录")
        return all_data
    
    async def _transform(
        self,
        task: ETLTask,
        data: list[dict[str, Any]]
    ) -> list[dict[str, Any]]:
        """转换数据"""
        logger.info(f"开始转换数据: {task.id}")
        
        transform_config = task.transform_config
        rules = transform_config.get("rules", [])
        
        transformed_data = []
        failed_count = 0
        
        for record in data:
            try:
                transformed_record = record.copy()
                
                # 应用转换规则
                for rule in rules:
                    rule_type = rule.get("type")
                    
                    if rule_type == "rename":
                        # 字段重命名
                        old_name = rule.get("from")
                        new_name = rule.get("to")
                        if old_name in transformed_record:
                            transformed_record[new_name] = transformed_record.pop(old_name)
                    
                    elif rule_type == "default":
                        # 默认值
                        field_name = rule.get("field")
                        default_value = rule.get("value")
                        if field_name not in transformed_record or transformed_record[field_name] is None:
                            transformed_record[field_name] = default_value
                    
                    elif rule_type == "format":
                        # 格式化
                        field_name = rule.get("field")
                        format_type = rule.get("format")
                        if field_name in transformed_record:
                            if format_type == "uppercase":
                                transformed_record[field_name] = str(transformed_record[field_name]).upper()
                            elif format_type == "lowercase":
                                transformed_record[field_name] = str(transformed_record[field_name]).lower()
                    
                    elif rule_type == "calculate":
                        # 计算字段
                        field_name = rule.get("field")
                        expression = rule.get("expression")
                        # 简单的计算
                        if "+" in expression:
                            parts = expression.split("+")
                            transformed_record[field_name] = sum(
                                transformed_record.get(p.strip(), 0) for p in parts
                            )
                
                transformed_data.append(transformed_record)
                
            except Exception as e:
                failed_count += 1
                logger.warning(f"记录转换失败: {e}")
        
        task.records_failed = failed_count
        logger.info(f"转换完成: {len(transformed_data)} 条记录, {failed_count} 条失败")
        
        return transformed_data
    
    async def _load(
        self,
        task: ETLTask,
        data: list[dict[str, Any]]
    ) -> int:
        """加载数据"""
        logger.info(f"开始加载数据: {task.id}")
        
        target_config = task.target_config
        datasource_id = target_config.get("datasource_id")
        table_name = target_config.get("table_name")
        load_strategy = target_config.get("strategy", "append")
        
        # 根据加载策略执行
        if load_strategy == "truncate":
            # 清空目标表
            # await self._connector_manager.execute_query(datasource_id, f"TRUNCATE TABLE {table_name}")
            pass
        
        elif load_strategy == "upsert":
            # 增量更新
            # 需要根据主键判断是插入还是更新
            pass
        
        # 批量插入
        batch_size = target_config.get("batch_size", 1000)
        loaded_count = 0
        
        for i in range(0, len(data), batch_size):
            batch = data[i:i + batch_size]
            # 执行批量插入
            # await self._connector_manager.batch_insert(datasource_id, table_name, batch)
            loaded_count += len(batch)
        
        logger.info(f"加载完成: {loaded_count} 条记录")
        return loaded_count
    
    def get_task_status(self, task_id: str) -> Optional[ETLTask]:
        """获取任务状态"""
        return self._tasks.get(task_id)
    
    def get_all_tasks(self) -> list[ETLTask]:
        """获取所有任务"""
        return list(self._tasks.values())
    
    async def cancel_task(self, task_id: str) -> bool:
        """取消任务"""
        task = self._tasks.get(task_id)
        if task and task.status == ETLStatus.PENDING:
            task.status = ETLStatus.CANCELLED
            return True
        return False
    
    async def retry_task(self, task_id: str) -> ETLResult:
        """重试任务"""
        task = self._tasks.get(task_id)
        if not task:
            return ETLResult(
                task_id=task_id,
                success=False,
                status=ETLStatus.FAILED,
                records_processed=0,
                duration_seconds=0,
                error="任务不存在"
            )
        
        if task.retry_count >= task.max_retries:
            return ETLResult(
                task_id=task_id,
                success=False,
                status=ETLStatus.FAILED,
                records_processed=0,
                duration_seconds=0,
                error="超过最大重试次数"
            )
        
        task.retry_count += 1
        task.status = ETLStatus.PENDING
        task.error_message = None
        
        return await self.execute_task(task_id)