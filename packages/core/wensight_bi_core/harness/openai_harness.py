"""
OpenAI Harness - 基于OpenAI的Agent引擎
"""

from typing import Any, Optional
import logging
import json

from wensight_bi_core.harness.base import BaseHarness, HarnessConfig, HarnessStatus
from wensight_bi_core.adapters.openai import OpenAIAdapter
from wensight_bi_core.adapters.base import AdapterConfig, FrameworkType
from wensight_bi_core.skill.base import BaseSkill

logger = logging.getLogger(__name__)


class OpenAIHarness(BaseHarness):
    """
    OpenAI Harness
    
    使用OpenAI API作为Agent引擎
    """
    
    def __init__(
        self,
        config: HarnessConfig,
        skills: Optional[list[BaseSkill]] = None,
        api_key: Optional[str] = None
    ):
        super().__init__(config, skills)
        
        # 创建适配器
        adapter_config = AdapterConfig(
            framework=FrameworkType.OPENAI,
            model=config.model,
            api_key=api_key,
            max_tokens=4096
        )
        self._adapter = OpenAIAdapter(adapter_config)
    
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
        self._status = HarnessStatus.RUNNING
        self._state.current_task = prompt
        
        # 添加用户消息到历史
        self._state.conversation_history.append({
            "role": "user",
            "content": prompt
        })
        
        # 转换Skills为工具
        tools = self._adapter.adapt_skills(list(self._skills.values()))
        
        # 执行对话循环
        iteration = 0
        final_response = None
        
        while iteration < self._config.max_iterations:
            iteration += 1
            
            try:
                # 调用OpenAI
                response = await self._adapter.invoke(
                    prompt=self._build_prompt(),
                    tools=tools,
                    system=self._config.system_prompt
                )
                
                # 解析响应
                parsed = self._adapter.parse_response(response)
                
                # 检查是否有工具调用
                if parsed["tool_calls"]:
                    for tool_call in parsed["tool_calls"]:
                        # 执行工具
                        result = await self.execute_skill(
                            tool_call["name"],
                            tool_call["arguments"]
                        )
                        
                        # 检查是否需要等待审核
                        if "approval_id" in result.metadata:
                            self._status = HarnessStatus.WAITING_APPROVAL
                            return {
                                "status": "waiting_approval",
                                "approval_id": result.metadata["approval_id"],
                                "skill": tool_call["name"],
                                "arguments": tool_call["arguments"]
                            }
                        
                        # 添加工具结果到历史
                        self._state.conversation_history.append({
                            "role": "tool",
                            "tool_call_id": tool_call["id"],
                            "content": result.model_dump_json()
                        })
                else:
                    # 没有工具调用，返回最终响应
                    final_response = parsed["content"]
                    break
                    
            except Exception as e:
                logger.error(f"Error in iteration {iteration}: {e}")
                self._status = HarnessStatus.FAILED
                return {
                    "status": "error",
                    "error": str(e)
                }
        
        self._status = HarnessStatus.COMPLETED
        return {
            "status": "completed",
            "response": final_response,
            "completed_steps": self._state.completed_steps,
            "results": self._state.results
        }
    
    async def step(self) -> Optional[dict[str, Any]]:
        """执行单步操作"""
        if self._status != HarnessStatus.RUNNING:
            return None
        
        tools = self._adapter.adapt_skills(list(self._skills.values()))
        
        response = await self._adapter.invoke(
            prompt=self._build_prompt(),
            tools=tools,
            system=self._config.system_prompt
        )
        
        parsed = self._adapter.parse_response(response)
        
        if parsed["tool_calls"]:
            tool_call = parsed["tool_calls"][0]
            result = await self.execute_skill(
                tool_call["name"],
                tool_call["arguments"]
            )
            return {
                "type": "tool_call",
                "skill": tool_call["name"],
                "result": result.model_dump()
            }
        else:
            return {
                "type": "response",
                "content": parsed["content"]
            }
    
    def _build_prompt(self) -> str:
        """构建提示"""
        # 从对话历史构建提示
        if not self._state.conversation_history:
            return self._state.current_task or ""
        
        # 获取最后一条用户消息
        for msg in reversed(self._state.conversation_history):
            if msg["role"] == "user":
                return msg["content"]
        
        return self._state.current_task or ""
    
    async def continue_after_approval(
        self,
        approval_id: str,
        approved: bool
    ) -> dict[str, Any]:
        """
        审核后继续执行
        
        Args:
            approval_id: 审核ID
            approved: 是否通过
            
        Returns:
            执行结果
        """
        await self.approve(approval_id, approved)
        
        if not approved:
            self._status = HarnessStatus.COMPLETED
            return {
                "status": "rejected",
                "approval_id": approval_id
            }
        
        # 找到对应的审核请求并执行
        for approval in self._state.pending_approvals:
            if approval["id"] == approval_id:
                result = await self.execute_skill(
                    approval["skill_name"],
                    approval["arguments"]
                )
                
                # 继续执行
                return await self.run(
                    "Continue with the task.",
                    context={"previous_result": result.model_dump()}
                )
        
        return {"status": "error", "error": "Approval not found"}