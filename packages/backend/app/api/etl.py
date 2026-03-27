"""
ETL API - ETL任务管理接口
"""

from typing import Any, Optional
from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel
from datetime import datetime

router = APIRouter(prefix="/etl", tags=["ETL"])


class ETLTaskCreate(BaseModel):
    """创建ETL任务请求"""
    name: str
    type: str  # full, incremental, realtime
    source_config: dict[str, Any]
    target_config: dict[str, Any]
    transform_config: Optional[dict[str, Any]] = None
    schedule: Optional[dict[str, Any]] = None


class ETLTaskResponse(BaseModel):
    """ETL任务响应"""
    id: str
    name: str
    type: str
    status: str
    source_config: dict[str, Any]
    target_config: dict[str, Any]
    records_extracted: int = 0
    records_transformed: int = 0
    records_loaded: int = 0
    started_at: Optional[datetime] = None
    finished_at: Optional[datetime] = None
    duration_seconds: Optional[float] = None
    error_message: Optional[str] = None


# 模拟任务存储
_tasks: dict[str, dict[str, Any]] = {}


@router.post("/tasks", response_model=dict[str, str])
async def create_task(task: ETLTaskCreate):
    """创建ETL任务"""
    import uuid
    
    task_id = str(uuid.uuid4())
    _tasks[task_id] = {
        "id": task_id,
        "name": task.name,
        "type": task.type,
        "status": "pending",
        "source_config": task.source_config,
        "target_config": task.target_config,
        "transform_config": task.transform_config or {},
        "records_extracted": 0,
        "records_transformed": 0,
        "records_loaded": 0,
        "created_at": datetime.now()
    }
    
    return {"id": task_id, "message": "任务创建成功"}


@router.get("/tasks", response_model=list[ETLTaskResponse])
async def list_tasks():
    """列出所有ETL任务"""
    return list(_tasks.values())


@router.get("/tasks/{task_id}", response_model=ETLTaskResponse)
async def get_task(task_id: str):
    """获取ETL任务详情"""
    if task_id not in _tasks:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    return _tasks[task_id]


@router.post("/tasks/{task_id}/execute")
async def execute_task(task_id: str, background_tasks: BackgroundTasks):
    """执行ETL任务"""
    if task_id not in _tasks:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    task = _tasks[task_id]
    
    if task["status"] == "running":
        raise HTTPException(status_code=400, detail="任务正在运行中")
    
    # 更新状态
    task["status"] = "running"
    task["started_at"] = datetime.now()
    
    # 模拟执行
    async def run_etl():
        import asyncio
        await asyncio.sleep(2)  # 模拟执行时间
        
        task["records_extracted"] = 1000
        task["records_transformed"] = 950
        task["records_loaded"] = 950
        task["status"] = "success"
        task["finished_at"] = datetime.now()
        task["duration_seconds"] = 2.0
    
    background_tasks.add_task(run_etl)
    
    return {"message": "任务开始执行", "task_id": task_id}


@router.post("/tasks/{task_id}/cancel")
async def cancel_task(task_id: str):
    """取消ETL任务"""
    if task_id not in _tasks:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    task = _tasks[task_id]
    
    if task["status"] != "running":
        raise HTTPException(status_code=400, detail="只能取消运行中的任务")
    
    task["status"] = "cancelled"
    task["finished_at"] = datetime.now()
    
    return {"message": "任务已取消", "task_id": task_id}


@router.post("/tasks/{task_id}/retry")
async def retry_task(task_id: str, background_tasks: BackgroundTasks):
    """重试ETL任务"""
    if task_id not in _tasks:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    task = _tasks[task_id]
    
    if task["status"] not in ["failed", "cancelled"]:
        raise HTTPException(status_code=400, detail="只能重试失败或取消的任务")
    
    # 重置状态
    task["status"] = "pending"
    task["error_message"] = None
    
    return {"message": "任务已重新排队", "task_id": task_id}


@router.get("/tasks/{task_id}/logs")
async def get_task_logs(task_id: str):
    """获取ETL任务日志"""
    if task_id not in _tasks:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    # 模拟日志
    logs = [
        {"time": "2024-01-01 10:00:00", "level": "INFO", "message": "开始抽取数据"},
        {"time": "2024-01-01 10:00:01", "level": "INFO", "message": "抽取完成: 1000条记录"},
        {"time": "2024-01-01 10:00:02", "level": "INFO", "message": "开始转换数据"},
        {"time": "2024-01-01 10:00:03", "level": "INFO", "message": "转换完成: 950条记录"},
        {"time": "2024-01-01 10:00:04", "level": "INFO", "message": "开始加载数据"},
        {"time": "2024-01-01 10:00:05", "level": "INFO", "message": "加载完成: 950条记录"},
    ]
    
    return {"task_id": task_id, "logs": logs}