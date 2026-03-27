"""
Skill执行器 - 执行Skill并管理执行上下文
"""

import asyncio
import time
import logging
from typing import Any, Optional, Callable
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor

from wensight_bi_core.skill.base import BaseSkill, SkillResult, SkillStatus

logger = logging.getLogger(__name__)


class ExecutionContext:
    """执行上下文"""
    
    def __init__(
        self,
        skill_name: str,
        user_id: Optional[str] = None,
        session_id: Optional[str] = None,
        workflow_id: Optional[str] = None,
        metadata: Optional[dict[str, Any]] = None
    ):
        self.skill_name = skill_name
        self.user_id = user_id
        self.session_id = session_id
        self.workflow_id = workflow_id
        self.metadata = metadata or {}
        self.start_time: Optional[float] = None
        self.end_time: Optional[float] = None
        self.status = SkillStatus.PENDING
    
    def start(self) -> None:
        """开始执行"""
        self.start_time = time.time()
        self.status = SkillStatus.RUNNING
    
    def complete(self, success: bool) -> None:
        """完成执行"""
        self.end_time = time.time()
        self.status = SkillStatus.SUCCESS if success else SkillStatus.FAILED
    
    @property
    def duration_ms(self) -> Optional[float]:
        """执行时长(毫秒)"""
        if self.start_time and self.end_time:
            return (self.end_time - self.start_time) * 1000
        return None


class SkillExecutor:
    """
    Skill执行器
    
    功能：
    - 执行Skill并记录结果
    - 超时控制
    - 重试机制
    - 执行日志
    """
    
    def __init__(
        self,
        default_timeout: int = 300,
        max_retries: int = 0,
        thread_pool: Optional[ThreadPoolExecutor] = None
    ):
        self._default_timeout = default_timeout
        self._max_retries = max_retries
        self._thread_pool = thread_pool or ThreadPoolExecutor(max_workers=10)
        self._execution_hooks: dict[str, list[Callable]] = {
            "before": [],
            "after": [],
            "error": []
        }
    
    def add_hook(self, hook_type: str, hook: Callable) -> None:
        """
        添加执行钩子
        
        Args:
            hook_type: 钩子类型 (before/after/error)
            hook: 钩子函数
        """
        if hook_type in self._execution_hooks:
            self._execution_hooks[hook_type].append(hook)
    
    async def execute(
        self,
        skill: BaseSkill,
        timeout: Optional[int] = None,
        retries: Optional[int] = None,
        context: Optional[ExecutionContext] = None
    ) -> SkillResult:
        """
        执行Skill
        
        Args:
            skill: Skill实例
            timeout: 超时时间(秒)
            retries: 重试次数
            context: 执行上下文
            
        Returns:
            SkillResult: 执行结果
        """
        timeout = timeout or self._default_timeout
        retries = retries if retries is not None else self._max_retries
        context = context or ExecutionContext(skill.name)
        
        # 执行前钩子
        await self._run_hooks("before", skill, context)
        
        context.start()
        last_error: Optional[str] = None
        
        for attempt in range(retries + 1):
            try:
                # 执行Skill（带超时）
                result = await asyncio.wait_for(
                    skill.execute(**context.metadata.get("params", {})),
                    timeout=timeout
                )
                
                context.complete(True)
                result.execution_time_ms = context.duration_ms
                
                # 执行后钩子
                await self._run_hooks("after", skill, context, result)
                
                return result
                
            except asyncio.TimeoutError:
                last_error = f"Skill execution timed out after {timeout}s"
                context.status = SkillStatus.TIMEOUT
                logger.warning(f"Skill {skill.name} timed out (attempt {attempt + 1})")
                
            except Exception as e:
                last_error = str(e)
                logger.error(f"Skill {skill.name} failed: {e} (attempt {attempt + 1})")
            
            # 重试前等待
            if attempt < retries:
                await asyncio.sleep(2 ** attempt)  # 指数退避
        
        # 所有重试都失败
        context.complete(False)
        result = SkillResult(
            success=False,
            error=last_error,
            metadata={"attempts": retries + 1}
        )
        
        # 错误钩子
        await self._run_hooks("error", skill, context, result)
        
        return result
    
    async def execute_batch(
        self,
        skills: list[tuple[BaseSkill, dict[str, Any]]],
        parallel: bool = True
    ) -> list[SkillResult]:
        """
        批量执行Skills
        
        Args:
            skills: [(skill, params), ...]
            parallel: 是否并行执行
            
        Returns:
            执行结果列表
        """
        if parallel:
            tasks = [
                self.execute(skill, context=ExecutionContext(
                    skill.name, 
                    metadata={"params": params}
                ))
                for skill, params in skills
            ]
            return await asyncio.gather(*tasks)
        else:
            results = []
            for skill, params in skills:
                result = await self.execute(
                    skill,
                    context=ExecutionContext(skill.name, metadata={"params": params})
                )
                results.append(result)
            return results
    
    async def _run_hooks(
        self,
        hook_type: str,
        skill: BaseSkill,
        context: ExecutionContext,
        result: Optional[SkillResult] = None
    ) -> None:
        """运行钩子"""
        for hook in self._execution_hooks.get(hook_type, []):
            try:
                if asyncio.iscoroutinefunction(hook):
                    await hook(skill, context, result)
                else:
                    hook(skill, context, result)
            except Exception as e:
                logger.error(f"Hook error: {e}")


class AuditAwareExecutor(SkillExecutor):
    """
    带审核的Skill执行器
    
    在执行需要审核的Skill前，会先创建审核记录
    """
    
    def __init__(self, audit_service: Any = None, **kwargs):
        super().__init__(**kwargs)
        self._audit_service = audit_service
    
    async def execute_with_audit(
        self,
        skill: BaseSkill,
        params: dict[str, Any],
        requester_id: str,
        context: Optional[ExecutionContext] = None
    ) -> tuple[str, SkillResult]:
        """
        执行Skill（带审核）
        
        Args:
            skill: Skill实例
            params: 执行参数
            requester_id: 请求者ID
            context: 执行上下文
            
        Returns:
            (审核ID, 执行结果)
        """
        # 如果需要审核，先创建审核记录
        if skill.requires_approval:
            audit_id = await self._create_audit_record(
                skill=skill,
                params=params,
                requester_id=requester_id
            )
            # 返回审核ID，等待审核通过后再执行
            return audit_id, SkillResult(
                success=False,
                error="Pending approval",
                metadata={"audit_id": audit_id, "status": "pending_approval"}
            )
        
        # 不需要审核，直接执行
        context = context or ExecutionContext(
            skill.name,
            user_id=requester_id,
            metadata={"params": params}
        )
        result = await self.execute(skill, context=context)
        return "", result
    
    async def execute_after_approval(
        self,
        audit_id: str,
        skill: BaseSkill,
        params: dict[str, Any]
    ) -> SkillResult:
        """
        审核通过后执行
        
        Args:
            audit_id: 审核ID
            skill: Skill实例
            params: 执行参数
            
        Returns:
            执行结果
        """
        # 更新审核状态
        if self._audit_service:
            await self._audit_service.update_status(audit_id, "approved")
        
        # 执行Skill
        context = ExecutionContext(
            skill.name,
            metadata={"params": params, "audit_id": audit_id}
        )
        result = await self.execute(skill, context=context)
        
        # 记录执行结果
        if self._audit_service:
            await self._audit_service.record_result(audit_id, result)
        
        return result
    
    async def _create_audit_record(
        self,
        skill: BaseSkill,
        params: dict[str, Any],
        requester_id: str
    ) -> str:
        """创建审核记录"""
        if self._audit_service:
            return await self._audit_service.create(
                skill_name=skill.name,
                skill_category=skill.category.value,
                params=params,
                requester_id=requester_id,
                risk_level=skill.risk_level.value
            )
        return f"audit_{skill.name}_{datetime.now().strftime('%Y%m%d%H%M%S')}"