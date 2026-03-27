"""
Agent引擎基类 - Harness抽象层
"""

from abc import ABC, abstractmethod
from typing import Any, Optional, Callable
from pydantic import BaseModel
from enum import Enum
import logging

from wensight_bi_core.skill.base import BaseSkill, SkillResult
from wensight_bi_core.adapters.base import FrameworkType

logger = logging.getLogger(__name__)


class HarnessStatus(str, Enum):
    """Harness状态"""
    IDLE = "idle"
    RUNNING = "running"
    WAITING_APPROVAL = "waiting_approval"
    COMPLETED = "completed"
    FAILED = "failed"


class HarnessConfig(BaseModel):
    """Harness配置"""
    framework: FrameworkType = FrameworkType.OPENAI
    model: str = "gpt-4"
    max_iterations: int = 10
    timeout: int = 300
    require_approval: bool = True
    system_prompt: str = "You are a helpful BI assistant."


class AgentState(BaseModel):
    """Agent状态"""
    conversation_history: list[dict[str, Any]] = []
    current_task: Optional[str] = None
    completed_steps: list[str] = []
    pending_approvals: list[dict[str, Any]] = []
    results: dict[str, Any] = {}


class BaseHarness(ABC):
    """
    Agent引擎基类
    
    Harness负责：
    - 管理Agent执行流程
    - 协调Skills调用
    - 处理审核流程
    - 记录执行状态
    """
    
    def __init__(
        self,
        config: HarnessConfig,
        skills: Optional[list[BaseSkill]] = None
    ):
        self._config = config
        self._skills: dict[str, BaseSkill] = {}
        self._state = AgentState()
        self._status = HarnessStatus.IDLE
        self._approval_callback: Optional[Callable] = None
        
        if skills:
            for skill in skills:
                self.register_skill(skill)
    
    @property
    def status(self) -> HarnessStatus:
        return self._status
    
    @property
    def state(self) -> AgentState:
        return self._state
    
    def register_skill(self, skill: BaseSkill) -> None:
        """注册Skill"""
        self._skills[skill.name] = skill
        logger.debug(f"Registered skill: {skill.name}")
    
    def unregister_skill(self, name: str) -> Optional[BaseSkill]:
        """注销Skill"""
        return self._skills.pop(name, None)
    
    def set_approval_callback(self, callback: Callable) -> None:
        """设置审核回调函数"""
        self._approval_callback = callback
    
    @abstractmethod
    async def run(
        self,
        prompt: str,
        context: Optional[dict[str, Any]] = None
    ) -> dict[str, Any]:
        """
        运行Agent
        
        Args:
            prompt: 用户提示
            context: 执行上下文
            
        Returns:
            执行结果
        """
        pass
    
    @abstractmethod
    async def step(self) -> Optional[dict[str, Any]]:
        """
        执行单步操作
        
        Returns:
            当前步骤结果
        """
        pass
    
    async def request_approval(
        self,
        skill_name: str,
        arguments: dict[str, Any],
        risk_level: str
    ) -> str:
        """
        请求审核
        
        Args:
            skill_name: Skill名称
            arguments: 参数
            risk_level: 风险等级
            
        Returns:
            审核ID
        """
        import uuid
        approval_id = str(uuid.uuid4())
        
        approval_request = {
            "id": approval_id,
            "skill_name": skill_name,
            "arguments": arguments,
            "risk_level": risk_level,
            "status": "pending"
        }
        
        self._state.pending_approvals.append(approval_request)
        self._status = HarnessStatus.WAITING_APPROVAL
        
        if self._approval_callback:
            await self._approval_callback(approval_request)
        
        return approval_id
    
    async def approve(self, approval_id: str, approved: bool) -> None:
        """
        处理审核结果
        
        Args:
            approval_id: 审核ID
            approved: 是否通过
        """
        for approval in self._state.pending_approvals:
            if approval["id"] == approval_id:
                approval["status"] = "approved" if approved else "rejected"
                break
        
        self._status = HarnessStatus.RUNNING
    
    async def execute_skill(
        self,
        skill_name: str,
        arguments: dict[str, Any]
    ) -> SkillResult:
        """
        执行Skill
        
        Args:
            skill_name: Skill名称
            arguments: 参数
            
        Returns:
            执行结果
        """
        skill = self._skills.get(skill_name)
        if not skill:
            return SkillResult(
                success=False,
                error=f"Unknown skill: {skill_name}"
            )
        
        # 检查是否需要审核
        if skill.requires_approval and self._config.require_approval:
            approval_id = await self.request_approval(
                skill_name,
                arguments,
                skill.risk_level.value
            )
            # 等待审核结果
            # 实际实现中应该使用事件或条件变量
            return SkillResult(
                success=False,
                error="Waiting for approval",
                metadata={"approval_id": approval_id}
            )
        
        # 直接执行
        result = await skill.execute(**arguments)
        self._state.results[skill_name] = result.model_dump()
        self._state.completed_steps.append(skill_name)
        
        return result
    
    def reset(self) -> None:
        """重置状态"""
        self._state = AgentState()
        self._status = HarnessStatus.IDLE
    
    def __repr__(self) -> str:
        return f"<Harness: {self._config.framework.value} [{self._status.value}]>"