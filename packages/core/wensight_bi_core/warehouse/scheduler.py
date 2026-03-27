"""
ETL调度引擎 - 执行和调度ETL作业
"""

from typing import Any, Optional, Callable
from datetime import datetime
from enum import Enum
import asyncio
import logging

logger = logging.getLogger(__name__)


class JobStatus(str, Enum):
    """作业状态"""
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    CANCELLED = "cancelled"


class JobExecution(BaseModel):
    """作业执行记录"""
    id: str
    job_id: str
    status: JobStatus
    start_time: datetime
    end_time: Optional[datetime] = None
    duration: Optional[int] = None  # 秒
    records_processed: int = 0
    error_message: Optional[str] = None
    logs: list[str] = []


from pydantic import BaseModel

from wensight_bi_core.warehouse.models import ETLJob


class ETLScheduler:
    """
    ETL调度引擎
    
    功能：
    - 执行ETL作业
    - 调度定时任务
    - 重试机制
    - 执行日志
    """
    
    def __init__(self, metadata_manager: Any = None):
        self._metadata_manager = metadata_manager
        self._executions: dict[str, JobExecution] = {}
        self._running_jobs: set[str] = set()
        self._job_handlers: dict[str, Callable] = {}
    
    def register_handler(self, job_type: str, handler: Callable):
        """注册作业处理器"""
        self._job_handlers[job_type] = handler
    
    async def execute_job(
        self,
        job: ETLJob,
        params: Optional[dict[str, Any]] = None
    ) -> JobExecution:
        """执行ETL作业"""
        
        execution_id = f"{job.id}_{datetime.now().strftime('%Y%m%d%H%M%S')}"
        
        execution = JobExecution(
            id=execution_id,
            job_id=job.id,
            status=JobStatus.PENDING,
            start_time=datetime.now()
        )
        
        self._executions[execution_id] = execution
        
        try:
            # 检查依赖
            if job.dependencies:
                for dep_id in job.dependencies:
                    if dep_id in self._running_jobs:
                        raise ValueError(f"依赖作业正在运行: {dep_id}")
            
            # 标记为运行中
            execution.status = JobStatus.RUNNING
            self._running_jobs.add(job.id)
            execution.logs.append(f"[{datetime.now()}] 作业开始执行")
            
            # 获取处理器
            handler = self._job_handlers.get(job.etl_type, self._default_handler)
            
            # 执行作业
            result = await handler(job, params or {}, execution)
            
            # 更新执行结果
            execution.status = JobStatus.SUCCESS
            execution.records_processed = result.get("records_processed", 0)
            execution.logs.append(f"[{datetime.now()}] 作业执行成功，处理 {execution.records_processed} 条记录")
            
        except Exception as e:
            execution.status = JobStatus.FAILED
            execution.error_message = str(e)
            execution.logs.append(f"[{datetime.now()}] 作业执行失败: {str(e)}")
            
            logger.error(f"ETL作业执行失败: {job.id}", exc_info=True)
            
            # 重试逻辑
            if execution.status == JobStatus.FAILED:
                retry_count = 0
                while retry_count < job.retry_count:
                    retry_count += 1
                    execution.logs.append(f"[{datetime.now()}] 第 {retry_count} 次重试...")
                    
                    await asyncio.sleep(job.retry_delay)
                    
                    try:
                        result = await handler(job, params or {}, execution)
                        execution.status = JobStatus.SUCCESS
                        execution.records_processed = result.get("records_processed", 0)
                        execution.logs.append(f"[{datetime.now()}] 重试成功")
                        break
                    except Exception as retry_error:
                        execution.logs.append(f"[{datetime.now()}] 重试失败: {str(retry_error)}")
        
        finally:
            # 清理
            self._running_jobs.discard(job.id)
            execution.end_time = datetime.now()
            execution.duration = int((execution.end_time - execution.start_time).total_seconds())
        
        return execution
    
    async def _default_handler(
        self,
        job: ETLJob,
        params: dict[str, Any],
        execution: JobExecution
    ) -> dict[str, Any]:
        """默认作业处理器"""
        
        execution.logs.append(f"[{datetime.now()}] 开始处理源表: {job.source_tables}")
        execution.logs.append(f"[{datetime.now()}] 目标表: {job.target_table}")
        
        # 模拟ETL处理
        await asyncio.sleep(1)
        
        return {
            "records_processed": 1000
        }
    
    async def execute_job_chain(
        self,
        jobs: list[ETLJob],
        params: Optional[dict[str, Any]] = None
    ) -> list[JobExecution]:
        """执行作业链"""
        
        executions = []
        
        # 按依赖关系排序
        sorted_jobs = self._sort_jobs_by_dependency(jobs)
        
        for job in sorted_jobs:
            execution = await self.execute_job(job, params)
            executions.append(execution)
            
            if execution.status == JobStatus.FAILED:
                # 作业失败，停止后续执行
                break
        
        return executions
    
    def _sort_jobs_by_dependency(self, jobs: list[ETLJob]) -> list[ETLJob]:
        """按依赖关系排序作业"""
        
        # 简单的拓扑排序
        job_map = {j.id: j for j in jobs}
        visited = set()
        result = []
        
        def visit(job_id: str):
            if job_id in visited:
                return
            visited.add(job_id)
            
            job = job_map.get(job_id)
            if job:
                for dep_id in job.dependencies:
                    if dep_id in job_map:
                        visit(dep_id)
                result.append(job)
        
        for job in jobs:
            visit(job.id)
        
        return result
    
    def get_execution(self, execution_id: str) -> Optional[JobExecution]:
        """获取执行记录"""
        return self._executions.get(execution_id)
    
    def list_executions(
        self,
        job_id: Optional[str] = None,
        status: Optional[JobStatus] = None,
        limit: int = 100
    ) -> list[JobExecution]:
        """列出执行记录"""
        executions = list(self._executions.values())
        
        if job_id:
            executions = [e for e in executions if e.job_id == job_id]
        
        if status:
            executions = [e for e in executions if e.status == status]
        
        # 按时间倒序
        executions.sort(key=lambda e: e.start_time, reverse=True)
        
        return executions[:limit]
    
    async def cancel_execution(self, execution_id: str) -> bool:
        """取消执行"""
        execution = self._executions.get(execution_id)
        if not execution:
            return False
        
        if execution.status == JobStatus.RUNNING:
            execution.status = JobStatus.CANCELLED
            execution.end_time = datetime.now()
            execution.logs.append(f"[{datetime.now()}] 作业被取消")
            return True
        
        return False


class ScheduleManager:
    """
    调度管理器
    
    功能：
    - 管理定时任务
    - Cron表达式解析
    - 任务触发
    """
    
    def __init__(self, scheduler: ETLScheduler):
        self._scheduler = scheduler
        self._scheduled_jobs: dict[str, dict[str, Any]] = {}
        self._running = False
    
    async def add_schedule(
        self,
        job: ETLJob,
        cron_expression: str
    ) -> str:
        """添加定时任务"""
        
        schedule_id = f"schedule_{job.id}"
        
        self._scheduled_jobs[schedule_id] = {
            "job": job,
            "cron": cron_expression,
            "next_run": self._calculate_next_run(cron_expression),
            "enabled": True
        }
        
        return schedule_id
    
    async def remove_schedule(self, schedule_id: str) -> bool:
        """移除定时任务"""
        if schedule_id in self._scheduled_jobs:
            del self._scheduled_jobs[schedule_id]
            return True
        return False
    
    async def start(self):
        """启动调度器"""
        self._running = True
        
        while self._running:
            await self._check_schedules()
            await asyncio.sleep(60)  # 每分钟检查一次
    
    async def stop(self):
        """停止调度器"""
        self._running = False
    
    async def _check_schedules(self):
        """检查并触发定时任务"""
        now = datetime.now()
        
        for schedule_id, schedule in self._scheduled_jobs.items():
            if not schedule["enabled"]:
                continue
            
            next_run = schedule["next_run"]
            
            if next_run and now >= next_run:
                # 触发执行
                job = schedule["job"]
                await self._scheduler.execute_job(job)
                
                # 更新下次执行时间
                schedule["next_run"] = self._calculate_next_run(schedule["cron"])
    
    def _calculate_next_run(self, cron_expression: str) -> datetime:
        """计算下次执行时间"""
        # 简化实现，实际应使用croniter库
        from datetime import timedelta
        
        # 解析cron表达式 (分 时 日 月 周)
        parts = cron_expression.split()
        if len(parts) != 5:
            return datetime.now() + timedelta(hours=1)
        
        # 简单处理：每小时执行
        return datetime.now() + timedelta(hours=1)